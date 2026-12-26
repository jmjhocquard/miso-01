"""MISO v4, the puppet: turns acting (poses, faces, contacts, all with a frame and a duration) into bone transforms, 24 frames a second.
Acting is written in words (see clips/): c.arm('L', 12, 'wave', 8) means: from frame 12 on, within 8 frames, his left arm goes into the pose `wave`.
Rules the solver keeps by itself:
- the shoulder goes along with a raised or reaching arm; arms turn in it and bend in the elbow; between two poses the directions turn, so hands move in arcs; what would enter the body or the bowl is pushed out;
- the elbow only bends its own way, the shoulder stays inside its cone (LIMITS); check.py measures both;
- a planted foot stays where it is while the bulb moves above it;
- stalk, ladle and bean are masses on springs; they start and end every clip at rest;
- squash keeps the volume."""
import math
import numpy as np
import rig, form, parts
from rig import BONES, A, unit, I3, SIDES, swing, SHO, ELB, WRI, UL, FL, HX, HZ, FWD
from fields import sstep
FPS = 24; G = 12.0                                              # units per second squared: he is small, but he falls like someone you can follow
NAMES = list(BONES); REST = {n: (b.R, b.p) for n, b in BONES.items()}
rad = math.radians
def rx(a): c, s = math.cos(a), math.sin(a); return A([[1, 0, 0], [0, c, -s], [0, s, c]])
def ry(a): c, s = math.cos(a), math.sin(a); return A([[c, 0, s], [0, 1, 0], [-s, 0, c]])
def rz(a): c, s = math.cos(a), math.sin(a); return A([[c, -s, 0], [s, c, 0], [0, 0, 1]])
def turn(axis, a):
    x = unit(A(axis, float)); K = A([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]]); return np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
def lean(fwd, side, twist): return rz(rad(twist)) @ ry(rad(side)) @ rx(rad(fwd))                          # degrees: forward, to his left, turning to his left
def quat(R):
    """x, y, z, w"""
    t = np.trace(R)
    if t > 0: s = math.sqrt(t + 1) * 2; q = [(R[2, 1] - R[1, 2]) / s, (R[0, 2] - R[2, 0]) / s, (R[1, 0] - R[0, 1]) / s, s / 4]
    else:
        i = int(np.argmax(np.diag(R))); j, k = (i + 1) % 3, (i + 2) % 3; s = math.sqrt(max(R[i, i] - R[j, j] - R[k, k] + 1, 1e-12)) * 2; q = [0, 0, 0, 0]; q[i] = s / 4; q[j] = (R[j, i] + R[i, j]) / s; q[k] = (R[k, i] + R[i, k]) / s; q[3] = (R[k, j] - R[j, k]) / s
    return unit(A(q))
def unquat(q): x, y, z, w = q; return A([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
def slerp(a, b, t):
    d = float(a @ b); b, d = (-b, -d) if d < 0 else (b, d)
    if d > .9995: return unit(a + (b - a) * t)
    w = math.acos(d); return (math.sin((1 - t) * w) * a + math.sin(t * w) * b) / math.sin(w)
def arc(a, b, t):
    """Turns the direction a into b along the shortest arc."""
    c = float(np.clip(a @ b, -1, 1)); w = math.acos(c)
    if w < 1e-4: return b
    if w > 3.10: m = unit(np.cross(a, [0, 1., 0]) + np.cross(a, [1., 0, 0]) * .3); return arc(a, m, 2 * t) if t < .5 else arc(m, b, 2 * t - 1)
    return (math.sin((1 - t) * w) * a + math.sin(t * w) * b) / math.sin(w)
# ------------------------------------------------------------------ timing
def ease(t, kind='io'):
    t = min(1., max(0., t))
    if kind == 'io': return t * t * (3 - 2 * t)
    if kind == 'in': return t * t
    if kind == 'out': return 1 - (1 - t) ** 2.4
    if kind == 'snap': return 1 - (1 - t) ** 4
    if kind == 'back': s = 1.55; u = t - 1; return u * u * ((s + 1) * u + s) + 1
    if kind == 'lin': return t
    raise KeyError(kind)
def track(keys, n):
    """Smooth curve through (frame, value) pairs that never overshoots a key: flat at every extreme."""
    k = sorted(keys); x, y = A([a for a, _ in k], float), A([b for _, b in k], float); f = np.arange(n + 1, dtype=float)
    if len(k) == 1: return np.full(n + 1, y[0])
    h = np.diff(x); d = np.diff(y) / h; m = np.zeros(len(k))
    for i in range(1, len(k) - 1):
        if d[i - 1] * d[i] > 0: w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]; m[i] = (w1 + w2) / (w1 / d[i - 1] + w2 / d[i])
    i = np.clip(np.searchsorted(x, f, side='right') - 1, 0, len(h) - 1); t = np.clip((f - x[i]) / h[i], 0, 1); a, b = (1 + 2 * t) * (1 - t) ** 2, t * (1 - t) ** 2; c, e = t * t * (3 - 2 * t), t * t * (t - 1); return a * y[i] + b * h[i] * m[i] + c * y[i + 1] + e * h[i] * m[i + 1]
def spring(x, hz, damp, n0=0):
    """Follows the curve x like a weight on a spring; returns how far behind it is. The first n0 frames are run in before."""
    w = 2 * math.pi * hz; y, v = x[0] * 1., np.zeros_like(x[0] * 1.); out = []; sub = 6; dt = 1 / FPS / sub; X = list(x[:1]) * n0 + list(x)
    for i in range(len(X)):
        a, b = X[max(i - 1, 0)], X[i]
        for s in range(sub): t = a + (b - a) * (s + 1) / sub; v = v + (w * w * (t - y) - 2 * damp * w * v) * dt; y = y + v * dt
        out.append(y)
    return A(out[n0:])
# ------------------------------------------------------------------ hands
HAND = dict(  # per finger (curl of the first joint, of the second), thumb (curl 1, curl 2), spread, thumb across the palm; degrees. The fingers stand in a fan by themselves: 0 is the fan he was modelled with
    relax=((8, 14), (10, 16), (14, 20), (8, 8), -2, 2), open=((-4, 2), (-6, 2), (-4, 4), (-6, 0), 3, -6), flat=((0, 2), (0, 2), (2, 4), (4, 4), -5, 0), rim=((44, 42), (46, 42), (44, 42), (10, 12), 0, 12), hang=((12, 20), (15, 23), (19, 27), (8, 10), -3, 5),
    fist=((62, 58), (64, 60), (64, 62), (30, 36), -8, 30), grasp=((52, 54), (54, 56), (56, 58), (26, 30), -3, 30), one=((-2, 2), (60, 58), (64, 60), (30, 44), -4, 36), two=((-4, 2), (-4, 2), (64, 62), (30, 38), 3, 34), three=((-4, 2), (-6, 2), (-4, 4), (36, 48), 4, 40), thumb=((62, 58), (64, 60), (64, 62), (-12, -6), -9, -14), pinch=((56, 40), (30, 36), (24, 34), (30, 26), 0, 34), point=((-2, 2), (60, 58), (64, 60), (30, 44), -4, 36), cup=((22, 30), (24, 30), (30, 32), (12, 20), 0, 14), splay=((-10, -4), (-12, -4), (-10, -2), (-10, -4), 8, -12), soft=((8, 14), (10, 16), (14, 20), (6, 8), 0, 0))
def fingers(a, b, w):
    f = lambda x, y: x + (y - x) * w; return tuple((f(p[0], q[0]), f(p[1], q[1])) if isinstance(p, tuple) else f(p, q) for p, q in zip(a, b))
# ------------------------------------------------------------------ arm poses, written for his left arm; the right one mirrors them
def rimhold(az, r=.0, dip=30, twist=0, hand='rim', el=0, lift=0., inward=False):
    """The palm lies on the lip of the bowl, the fingers hang outside. az: degrees from the front towards his own side."""
    a = rad(az); o = A([math.sin(a), -math.cos(a), 0]); t = A([-math.cos(a), -math.sin(a), 0]); o2 = (o * math.cos(rad(twist)) + t * math.sin(rad(twist))) * (-1 if inward else 1); f = unit(o2 * math.cos(rad(dip)) - A([0, 0, 1.]) * math.sin(rad(dip))); b = unit(o2 * math.sin(rad(dip)) + A([0, 0, 1.]) * math.cos(rad(dip)))
    pad = o * form.RIM_R + A([0, 0, form.RIM + .0026 + lift]); p = pad - f * .036 + b * .0235 + o * r; return dict(space='bowl', p=p, f=f, b=b, el=el, hand=hand, pole=None, az=az, how=dict(r=r, dip=dip, twist=twist, hand=hand, el=el, lift=lift, inward=inward))
def onbody(az, z, lie, hand='soft', gap=0., tip=0., el=0., sh=0.):
    """The palm lies on his own skin at the bearing az and the height z. lie: where the fingers point, 0 = to the middle, 90 = up; gap: how far the palm stays off; tip: finger tips off the skin, degrees."""
    q, n = form.surf(A(float(az)), A(form.u_at(z))), form.normal(A(float(az)), A(form.u_at(z))); side = unit(np.cross(n, [0, 0, 1.])); side = side if side[0] < 0 else -side; up = unit(np.cross(n, side)); up = up if up[2] > 0 else -up; f = side * math.cos(rad(lie)) + up * math.sin(rad(lie)); b = n; f, b = f * math.cos(rad(tip)) + n * math.sin(rad(tip)), n * math.cos(rad(tip)) - f * math.sin(rad(tip)); return at_('chest', q + n * (.0255 + gap) - f * .034, f, b, hand, None, el, sh)
def at_(space, p, f, b, hand='relax', pole=None, el=0., sh=0.): return dict(space=space, p=A(p, float), f=unit(A(f, float)), b=unit(A(b, float)), hand=hand, pole=pole, el=el, sh=sh)
ARMS = dict(
    # at rest: the upper arm lies against the flank, the forearm falls forward, the hand hangs. The two sides differ a little
    side=at_('chest', (.262, -.150, .156), (-.10, -.36, -.93), (.92, -.38, .04), 'hang'), side2=at_('chest', (.268, -.136, .166), (-.08, -.28, -.96), (.94, -.34, .02), 'relax'),
    low=at_('chest', (.268, -.196, .178), (.06, -.58, -.81), (.74, -.48, .40), 'soft'), pocket=onbody(50, .205, -14, 'relax'), brace=at_('chest', (.262, -.215, .176), (.16, -.84, -.50), (.26, -.44, .86), 'open'),
    rim=rimhold(56, dip=24), rim_front=rimhold(45, dip=26, twist=6), rim_wide=rimhold(66, dip=30), rim_low=rimhold(48, dip=34, hand='hang'), rim_rest=rimhold(60, dip=34, hand='hang'), rim_push=rimhold(62, dip=16, hand='flat'),
    out=at_('chest', (.312, -.182, .236), (.74, -.50, -.28), (.34, -.02, .94), 'soft'), balance=at_('chest', (.318, -.172, .318), (.82, -.42, -.14), (.18, .02, .98), 'soft'), poise=at_('chest', (.318, -.186, .346), (.36, -.52, .76), (-.08, .76, .62), 'open'),
    up=at_('chest', (.276, -.196, .456), (.30, -.38, .87), (.44, .84, -.08), 'open'), cheer=at_('chest', (.300, -.200, .450), (.48, -.38, .79), (.40, .82, -.10), 'splay'), wave=at_('chest', (.306, -.196, .436), (.28, -.30, .91), (.12, .98, .06), 'open'), count=at_('chest', (.250, -.226, .392), (.12, -.10, .98), (.06, .99, .10), 'fist'),
    hips=onbody(56, .185, -56, 'relax'), back=onbody(88, .205, 222, 'relax'), aside=at_('chest', (.346, -.076, .292), (.92, -.18, -.06), (.06, -.04, .99), 'relax'),
    belly=onbody(24, .222, 6, 'soft'), rub=onbody(16, .240, 10, 'flat'), hug=onbody(16, .262, 4, 'soft'),
    clasp=at_('chest', (.076, -.272, .262), (-.74, -.46, .48), (.60, -.76, .22), 'soft'), clap=at_('chest', (.080, -.274, .286), (-.64, -.46, .61), (.72, -.62, .30), 'flat'), clap_open=at_('chest', (.156, -.262, .292), (-.22, -.66, .71), (.95, -.02, .28), 'flat'), hold=at_('chest', (.104, -.272, .266), (-.66, -.66, .20), (.36, -.55, -.62), 'cup'),
    chin=onbody(13, .312, 44, 'soft', .004), mouth=onbody(12, .350, 30, 'soft', .010, 5), cheek=onbody(25, .285, 32, 'relax', .0045), whisper=at_('chest', (.142, -.268, .326), (-.38, -.12, .92), (.80, -.58, .16), 'flat'),
    eyes=onbody(form.EYE_A, form.EYE_Z - .012, 58, 'flat', .008), brow=onbody(27, .450, 24, 'flat', .012, 10),
    reach=at_('chest', (.212, -.272, .302), (.06, -.97, .10), (.20, .05, .98), 'open'), point=at_('chest', (.205, -.270, .318), (.02, -1., .10), (.42, .06, .90), 'point'), thumb=at_('chest', (.206, -.258, .306), (-.10, -.98, .10), (.97, -.12, .05), 'thumb'), stop=at_('chest', (.230, -.252, .346), (.08, -.22, .97), (.10, .97, .18), 'splay'),
    offer=at_('chest', (.166, -.262, .270), (-.10, -.95, .26), (.22, -.24, -.94), 'cup'), palm_up=at_('chest', (.270, -.235, .276), (.45, -.80, .20), (.05, .22, -.98), 'open'), shrug=at_('chest', (.322, -.182, .302), (.72, -.52, .30), (.25, .10, -.97), 'open', sh=22), catch=at_('chest', (.166, -.266, .330), (-.10, -.75, .60), (.25, -.35, -.80), 'cup'))
def pose_of(p):
    if isinstance(p, dict): return p
    return ARMS[p]
# ------------------------------------------------------------------ faces
# up, lo: angle of the edge of the upper and lower lid above the middle of the ball (L, R); roll: outer corner down (sad) or up (cross); pup: size of the pupil; eye: size of the eye
# brow: height, tilt (positive = inner end up, worried), nearer to the middle; mouth: w width, c corners up, o open, u share of the opening that goes up, r how round, k cat, a one corner higher, s to one side, p forward
_f = lambda up=(50, 48), lo=(-60, -60), roll=(5, 5), pup=1., eye=1., bz=0., br=(0, 0), bx=0., bz2=0., w=1., c=.0035, o=0., u=.2, r=0., k=0., a=0., s=0., p=0., tongue=0.: dict(up=up, lo=lo, roll=roll, pup=pup, eye=eye, bz=bz, br=br, bx=bx, bz2=bz2, w=w, c=c, o=o, u=u, r=r, k=k, a=a, s=s, p=p, tongue=tongue)
FACES = dict(
    calm=_f((60, 58), roll=(9, 9), pup=1.09, bz=.004, br=(10, 10), c=.0062), open=_f((63, 61), (-64, -64), (9, 9), pup=1.06, bz=.010, br=(12, 12), c=.0055), soft=_f((58, 56), (-46, -46), (10, 10), pup=1.09, bz=.005, br=(12, 12), c=.0085), happy=_f((50, 48), (-27, -27), (7, 7), pup=1.10, bz=.008, c=.0115, w=1.12), joy=_f((22, 22), (21, 21), bz=.014, c=.012, w=1.14, o=.030, u=.12, tongue=1.), smile=_f((20, 20), (19, 19), bz=.010, c=.013, w=1.15), beam=_f((50, 50), (-26, -26), pup=1.14, eye=1.04, bz=.016, c=.012, w=1.10, o=.026, u=.12, tongue=1.),
    laugh=_f((25, 25), (24, 24), bz=.017, br=(6, 6), c=.010, w=1.2, o=.043, u=.16, tongue=1.), surprise=_f((64, 64), (-60, -60), pup=.80, eye=1.10, bz=.027, w=.60, c=0, o=.026, u=.42, r=1., p=.003), gasp=_f((66, 66), (-62, -62), pup=.70, eye=1.13, bz=.031, w=.72, c=-.002, o=.044, u=.38, r=1.),
    sad=_f((45, 41), (-36, -36), (3, 11), pup=1.12, bz=.004, br=(26, 26), bx=.004, w=.86, c=-.0085), cry=_f((8, 6), (-6, -6), (15, 15), bz=.006, br=(30, 30), bx=.005, w=.95, c=-.011, o=.018, u=.55), worry=_f((44, 42), (-48, -48), (8, 8), pup=.90, bz=.010, br=(24, 24), bx=.003, w=.84, c=-.0035, k=.0022), confused=_f((50, 22), (-46, -30), (0, 6), pup=.95, bz=.008, bz2=.022, br=(14, -14), w=.74, c=-.001, a=.0050, s=.010),
    sleepy=_f((3, 0), (-34, -34), (4, 4), bz=.004, br=(8, 8), w=.8, c=.001), asleep=_f((-34, -34), (-35, -35), (2, 2), bz=-.004, br=(4, 4), w=.62, c=.0022), snore=_f((-34, -34), (-35, -35), (2, 2), bz=-.002, br=(6, 6), w=.50, c=0, o=.011, u=.3, r=1.), yawn=_f((12, 12), (11, 11), (8, 8), bz=.020, br=(16, 16), w=.86, c=-.002, o=.060, u=.36, r=1., tongue=1.), squeeze=_f((-3, -3), (-3.5, -3.5), (-9, -9), bz=-.013, br=(-16, -16), bx=-.004, w=.92, c=.001),
    shy=_f((54, 49), (-22, -22), (3, 12), pup=1.18, bz=.012, br=(26, 26), bx=.003, w=.62, c=.0060, a=.002), smug=_f((45, 38), (-16, -16), (7, 7), pup=1.10, bz=.006, bz2=.010, br=(6, 6), w=1.05, c=.0092, a=.0045, s=.005), content=_f((-28, -28), (-29, -29), bz=.006, c=.0095, w=1.0), cat=_f((51, 48), (-22, -22), (2, 6), pup=1.12, bz=.010, c=.0065, k=.0058, w=.98),
    cross=_f((17, 15), (-26, -26), (-20, -23), pup=.90, bz=-.014, br=(-26, -26), bx=-.004, w=.80, c=-.0065, p=.002), pout=_f((45, 43), (-28, -28), (7, 7), pup=1.05, bz=.002, br=(12, 12), w=.56, c=-.0030, p=.0085, r=.5), blow=_f((44, 42), (-34, -34), bz=.006, w=.40, c=0, o=.010, u=.5, r=1., p=.012), effort=_f((14, 12), (5, 5), (8, 8), bz=.000, br=(16, 16), bx=.002, w=.90, c=-.001, k=.0030, o=.006, u=.4), focus=_f((52, 50), (-24, -24), (7, 7), pup=1.08, bz=.004, br=(9, 9), w=.62, c=.0045, a=.0015, s=.006),
    slurp=_f((18, 18), (17, 17), bz=.010, w=.46, c=0, o=.014, u=.4, r=1., p=.008), smell=_f((-26, -26), (-27, -27), bz=.014, br=(6, 6), w=.72, c=.0060), relief=_f((-24, -24), (-25, -25), (5, 5), bz=.010, br=(12, 12), w=.84, c=.0075, o=.013, u=.3, r=.8), dizzy=_f((40, 28), (-36, -30), (3, 3), pup=.72, bz=.006, bz2=-.006, br=(16, 8), w=.95, c=-.001, k=.0040, o=.006), say=_f((50, 47), pup=1.02, bz=.006, c=.005, w=.9, o=.016, u=.15), tongue_out=_f((34, 14), (-16, -10), bz=.010, bz2=.006, w=1.0, c=.009, o=.012, u=.05, tongue=2.2))
def unlean(up, s):
    """His eyes look a little outwards, so from the front the edge of a half-closed lid seems to fall towards the nose, and he looks cross when he is not. The lid is rolled back by as much. The camera likes to stand on his left, so his right eye needs more."""
    return float(np.interp(up, (-22, 0, 18, 42, 54, 62), (0, .5, 1.5, 2, 1, 0) if s > 0 else (0, 3, 7.5, 9, 4, 0)))
def mixface(a, b, w):
    f = lambda x, y: tuple(p + (q - p) * w for p, q in zip(x, y)) if isinstance(x, tuple) else x + (y - x) * w; return {k: f(a[k], b[k]) for k in a}
def face_of(f, **k):
    if isinstance(f, dict): g = dict(f)
    else: g = dict(FACES[f])
    g.update(k); return g
LEG_MAX = 1.50                                                                                      # a leg longer than this would show: the foot leaves the ground instead
STRETCH = 1.04                                                  # an arm may give by this much and no more
# What his body allows. The shoulder sits on the front of the widest ring of the bulb, so the bulb itself is in the way behind and across; the numbers are where his skin starts to fold or his silhouette looks out of joint.
LIMITS = dict(raise_=58, back=.26, back_up=.10, across=-.10, elbow=(8, 112), roll=(-82, 96), wrist=54, twist=(-88, 88), gaze=(23, 19))
TABLE = A([-.78, -.30, 0.])                                     # where he stands when he is out of the bath

# ------------------------------------------------------------------ one clip
HOME = dict(  # the two places he lives in: every clip starts and ends in one of them, at rest
    bath=dict(root=(0., 0., form.BATH), yaw=0., fwd=3., side=-2.5, arms=('rim', 'rim_front'), face='calm'),
    table=dict(root=tuple(TABLE), yaw=0., fwd=1.5, side=0., arms=('side', 'side'), face='calm'),
    bed=dict(root=(0., 0., form.BATH), yaw=0., fwd=-5., side=-6., pz=-.012, cs=-6., arms=('rim_low', 'rim_rest'), face='asleep'))
CHAN = dict(X=0, Y=0, Z=0, yaw=0, px=0, py=0, pz=0, fwd=0, side=0, tw=0, cf=0, cs=0, ct=0, sq=1, tuck=0, bX=0, bY=0, bZ=0, bfwd=0, bside=0, byaw=0, Lp=0, Rp=0, Ltoe=0, Rtoe=0, breath=1, pup=1, stf=0, sts=0, ride=1, fill=0)
FOOT0 = {'L': form.ANK * A([1, 1, 1]), 'R': form.ANK * A([-1, 1, 1])}
class Clip:
    def __init__(c, name, n, start='bath', end=None, loop=False, cat='', line=''):
        c.name, c.n, c.start, c.end, c.loop, c.cat, c.line = name, n, start, end or start, loop, cat, line; c.keys = {}; c.arms = {'L': [], 'R': []}; c.faces, c.looks, c.blinks, c.beans, c.ladles, c.events, c.moves, c.steps, c.foods, c.airs = [], [], [], [(0, 'ladle', {})], [], [], [], {'L': [], 'R': []}, [], []; c.kicks, c.limps = [], []
        c.pos = A(HOME[start]['root'], float); c.face(-1, HOME[start]['face'], 0); [c.arm(s, -1, HOME[start]['arms'][i], 0) for i, (s, _) in enumerate(SIDES)]
    # -- acting
    def k(c, ch, *fv):
        """Keys of a channel: frame, value, frame, value ..."""
        assert ch in CHAN, ch; c.keys.setdefault(ch, []); c.keys[ch] += list(zip(fv[::2], fv[1::2])); return c
    def arm(c, side, f, pose, /, t=8, kind='io', wag=None, **over):
        """wag = (what, degrees or units, turns per second, frames it lasts): the hand waves, shakes, rubs. off: lifted off by so much, away from the palm; d: moved by so much."""
        off, d = over.pop('off', 0.), A(over.pop('d', (0, 0, 0)), float)
        for s in (('L', 'R') if side == 'LR' else (side,)):
            q = {**pose_of('side2' if pose == 'side' and s == 'R' else pose), **over}
            if off or d.any(): q['p'] = q['p'] + unit(A(q['b'], float)) * off + d
            c.arms[s].append((f, q, t, kind, wag))
        return c                                    # at rest his two arms do not hang alike
    def face(c, f, name, /, t=5, kind='io', **over): c.faces.append((f, face_of(name, **over), t, kind)); return c
    def look(c, f, yaw, pitch=0, t=4): c.looks.append((f, yaw, pitch, t)); return c
    def blink(c, *fs): c.blinks += fs; return c
    def bean(c, f, where, **k): c.beans.append((f, where, k)); return c
    def food(c, f, j, where, t=5, **k): c.foods.append((f, j, where, t, k)); return c                      # a floating piece goes into the ladle or back into the broth
    def ladle(c, f, p, t=10, space='chest', up=1., kind='io', wag=None): c.ladles.append((f, None if p is None else A(p, float), t, space, up, kind, wag)); return c
    def move(c, f0, f1, to, kind='io', feet=True):
        """Moves him. kind 'jump': gravity decides how high; anything else is a timing for a slide."""
        to = A(to, float); c.moves.append((f0, f1, c.pos.copy(), to, kind)); 
        if kind == 'jump': c.airs.append((f0, f1, feet))
        c.pos = to; return c
    def step(c, side, f, t, dx=0., dy=0., yaw=0., h=.030, dz=0.): c.steps[side].append((f, t, A([dx, dy, dz]), yaw, h)); return c        # where the foot goes, from its place under him
    def kick(c, f, j, vx, vy): c.kicks.append((f, j, A([vx, vy], float))); return c                       # a push for one floating piece
    def limp(c, f0, f1, t=4): c.limps.append((f0, f1, t)); return c                                        # the feet leave the ground and hang on the body
    def splash(c, f, power=1., at=None, kind='splash'): c.events.append(dict(f=f, kind=kind, power=power, at=at)); return c
    def event(c, f, kind, **k): c.events.append(dict(f=f, kind=kind, **k)); return c
    # -- curves
    def curve(c, ch):
        base = CHAN[ch]; h0, h1 = HOME[c.start].get(ch, base), HOME[c.end].get(ch, base); ks = sorted(dict(c.keys.get(ch, [])).items())
        if not any(f <= 0 for f, _ in ks): ks.append((0, h0 if ch in HOME[c.start] or not ks else h0))
        if not any(f >= c.n for f, _ in ks): ks.append((c.n, h1))
        return track(ks, c.n)
def _fold(events, i, blend, first):
    v = first
    for e in events:
        f, x, t, kind = e[:4]
        if i < f and not (t == 0 and i >= f): break
        w = 1. if t <= 0 else ease((i - f) / t, kind); v = x if w >= 1 else blend(v, x, w)
    return v
def _mir(v, s): return A([v[0] * s, v[1], v[2]])
S_IN = {S: BONES['shoulder_' + S].p for S, _ in SIDES}
NEAR = math.sqrt(UL * UL + FL * FL - 2 * UL * FL * math.cos(rad(180 - LIMITS['elbow'][1])))         # as near as a hand can come to its own shoulder
def ik(S, W, pole, el=0.):
    """Two bones from S to W: both directions, what is missing, the side of the elbow, and how much the arm had to give."""
    v = W - S; d = float(np.linalg.norm(v)); u = v / max(d, 1e-9); far = (UL + FL) * .9992; k = min(max(d / far, 1.), STRETCH); a_, b_ = UL * k, FL * k; near = NEAR; miss = max(d - far * k, 0) + max(near - d, 0); d = min(max(d, near), far * k)
    q = pole - u * (pole @ u); q = q / max(np.linalg.norm(q), 1e-6)
    if el: q = turn(u, rad(el)) @ q
    a = math.acos(np.clip((a_ * a_ + d * d - b_ * b_) / (2 * a_ * d), -1, 1)); d1 = u * math.cos(a) + q * math.sin(a); d2 = unit(S + u * d - (S + d1 * a_)); return d1, d2, miss, q, k
# the natural arm, measured on his left side; the right one is its mirror
D1, D2 = unit(ELB - SHO), unit(WRI - ELB); FOLD = unit(D2 - D1 * (D2 @ D1)); HREST = BONES['fore_L'].R.T @ BONES['hand_L'].R
def _smin(x, hi, k): return x if x < hi - k else hi - k + k * (1 - math.exp(-(x - hi + k) / k))            # runs softly into a limit
def _between(x, lo, hi, k): return -_smin(-_smin(x, hi, k), -lo, k)
def roll_of(d1, d2):
    """Turn of the upper arm about itself, seen in the side to which the elbow folds; 0 = as modelled."""
    ref = swing(BONES['upper_L'].R, d1) @ (BONES['upper_L'].R.T @ FOLD); b = d2 - d1 * (d2 @ d1); m = np.linalg.norm(b)
    return 0. if m < .03 else math.degrees(math.atan2(np.cross(ref, b) @ d1, ref @ b))
def angles(s, d1, d2, H):
    """Raise, backward share, elbow, roll of the upper arm, bend and twist of the wrist: what check.py and the pose suite measure."""
    m = A([s, 1, 1]); a, b, f, z = d1 * m, d2 * m, H[:, 1] * m, H[:, 2] * m; Rf = swing(swing(BONES['upper_L'].R, a), b); q = quat((Rf @ HREST).T @ rig.frame(f, z)); tw = 2 * math.atan2(q[1], q[3]); tw = (tw + math.pi) % (2 * math.pi) - math.pi
    return dict(raise_=math.degrees(math.asin(np.clip(a[2], -1, 1))), back=float(a[1]), across=float(a[0]), elbow=math.degrees(math.acos(np.clip(a @ b, -1, 1))), roll=roll_of(a, b), wrist=math.degrees(math.acos(np.clip(b @ f, -1, 1))), twist=math.degrees(tw))
def natural(s, d1, d2, H):
    """Brings an arm back into what the body allows; every limit is soft, so nothing stops with a jerk."""
    L = LIMITS; m = A([s, 1, 1]); a, b = d1 * m, d2 * m; f, z = H[:, 1] * m, H[:, 2] * m
    el = math.degrees(math.asin(np.clip(a[2], -1, 1))); e2 = _smin(el, L['raise_'], 8); back = L['back'] + (L['back_up'] - L['back']) * sstep(0, 35, e2); y = _smin(float(a[1]), back, .08); x = -_smin(-float(a[0]), -L['across'], .08)
    if abs(e2 - el) > .01 or abs(y - a[1]) > 1e-4 or abs(x - a[0]) > 1e-4: h = unit(A([x, y, 0.]) + 1e-9) * math.cos(rad(e2)); a0 = unit(A([h[0], h[1], math.sin(rad(e2))])); T = swing(np.eye(3)[:, [2, 0, 1]] @ np.eye(3), a0); a_old = a; a = a0; b = unit(b + (a_old - a) * (UL / FL))      # the hand still wants to go where it was going
    be = math.degrees(math.acos(np.clip(a @ b, -1, 1))); b2 = _between(be, *L['elbow'], 4); r = roll_of(a, b); r2 = _between(r, *L['roll'], 10) if be > 3 else r; side = b - a * (b @ a); n_ = np.linalg.norm(side); side = side / n_ if n_ > .01 else swing(BONES['upper_L'].R, a) @ (BONES['upper_L'].R.T @ FOLD)
    if abs(r2 - r) > .01: side = turn(a, rad(r2 - r)) @ side
    if abs(b2 - be) > .01 or abs(r2 - r) > .01: b = unit(a * math.cos(rad(b2)) + side * math.sin(rad(b2)))
    Rf = swing(swing(BONES['upper_L'].R, a), b); N0 = Rf @ HREST; H_ = rig.frame(f, z); q = quat(N0.T @ H_); tw = 2 * math.atan2(q[1], q[3]); tw = (tw + math.pi) % (2 * math.pi) - math.pi; t2 = rad(_between(math.degrees(tw), *L['twist'], 10)); w = math.degrees(math.acos(np.clip(b @ H_[:, 1], -1, 1))); w2 = _smin(w, L['wrist'], 7)
    if abs(t2 - tw) > 1e-4 or w - w2 > .01:
        ft = arc(b, H_[:, 1], w2 / max(w, 1e-6)) if w - w2 > .01 else H_[:, 1]; H_ = swing(N0 @ ry(t2), ft)
    return a * m, b * m, rig.frame(H_[:, 1] * m, H_[:, 2] * m)
def bend_of(s, d1, d2):
    """The arm as its joints feel it: how far the elbow is bent and to which side it folds. Poses are blended in these, never in space, so the way between two poses is one an arm can go."""
    m = A([s, 1, 1]); a, b = d1 * m, d2 * m; return math.degrees(math.acos(np.clip(a @ b, -1, 1))), roll_of(a, b)
def bones_of(s, d1, be, ro):
    m = A([s, 1, 1]); a = d1 * m; ref = swing(BONES['upper_L'].R, a) @ (BONES['upper_L'].R.T @ FOLD); side = turn(a, rad(ro)) @ ref; return unit(a * math.cos(rad(be)) + side * math.sin(rad(be))) * m
def wrist_of(s, d1, d2, H):
    """The hand as the wrist feels it: turn of the forearm and direction in its axes. Poses are blended in these, so a hand always turns the way a wrist can."""
    m = A([s, 1, 1]); N0 = swing(swing(BONES['upper_L'].R, d1 * m), d2 * m) @ HREST; Hl = rig.frame(H[:, 1] * m, H[:, 2] * m); q = quat(N0.T @ Hl); tw = 2 * math.atan2(q[1], q[3]); tw = (tw + math.pi) % (2 * math.pi) - math.pi; return tw, (N0 @ ry(tw)).T @ Hl[:, 1]
def hand_of(s, d1, d2, tw, fl):
    m = A([s, 1, 1]); N0 = swing(swing(BONES['upper_L'].R, d1 * m), d2 * m) @ HREST @ ry(tw); Hl = swing(N0, unit(N0 @ fl)); return rig.frame(Hl[:, 1] * m, Hl[:, 2] * m)
def finger_frames(S, s, fid, F_, x=0.):
    """Turns of the two bones of a finger for its curl; x opens (-) or closes (+) it, in degrees."""
    if fid == 3: th, opp = F_[3], F_[5]; return _loc[f'f3a_{S}'][0] @ ry(rad(opp * .6 * s)) @ rz(rad(opp * .55 * s)) @ rx(-rad(th[0] + x)), _loc[f'f3b_{S}'][0] @ rx(-rad(th[1] + x * .6))
    a, b = F_[{1: 0, 2: 1, 4: 2}[fid]]; sp = {1: 1., 2: 0., 4: -1.}[fid] * F_[4] * s; return _loc[f'f{fid}a_{S}'][0] @ rz(rad(-sp)) @ rx(-rad(a + x)), _loc[f'f{fid}b_{S}'][0] @ rx(-rad(b + x * .7))
XS = np.arange(6., -76., -3.)
def grip(S, s, rows, frames):
    """Fingers near the clay close on it and stop where they touch: each one opens just as far as it must."""
    N = len(rows); add = np.zeros((N, 4)); near = [i for i in range(N) if form.bowl((frames[i][0] @ (rows[i][6] + (rows[i][0] * UL + rows[i][1] * FL) * rows[i][7] + rows[i][2][:, 1] * .05) + frames[i][1])[None])[0] < .085]
    if not near: return
    P, R_ = [], None; seg = ((0, .45, .0166), (0, 1., .0164), (1, .30, .0160), (1, .58, .0157), (1, .82, .0150))
    for i in near:
        d1, d2, H, F_, _, inn, J, k = rows[i]; Rw, tw = frames[i]; W = J + (d1 * UL + d2 * FL) * k
        for fid in (1, 2, 4, 3):
            ta, tb_ = _loc[f'f{fid}a_{S}'][1], _loc[f'f{fid}b_{S}'][1]; L1, L2 = float(np.linalg.norm(tb_)), BONES[f'f{fid}b_{S}'].len
            for x in XS: A1, B1 = finger_frames(S, s, fid, F_, x); C1 = A1 @ B1; o = ta + A1 @ tb_; Q = [ta + A1[:, 1] * (L1 * t) if q == 0 else o + C1[:, 1] * (L2 * t) for q, t, _ in seg]; P += [Rw @ (W + H @ v) + tw for v in Q]
    D = form.bowl(A(P)).reshape(len(near), 4, len(XS), len(seg)) - A([r for _, _, r in seg]); free = D.min(3)
    for n_, i in enumerate(near):
        for j in range(4):
            v = free[n_, j]; x0 = int(np.where(XS == 0)[0][0])
            if v[x0] > .0004: continue
            ok = np.where(v[x0:] >= 0)[0]; k = x0 + int(ok[0]) if len(ok) else x0 + int(v[x0:].argmax()); a, b = v[k - 1], v[k]; add[i, j] = XS[k] + (3. * np.clip(b / max(b - a, 1e-6), 0, 1) if len(ok) else 0.)
    for _ in range(2): Y = add.copy(); Y[1:-1] = np.minimum(add[1:-1], (add[:-2] + 2 * add[1:-1] + add[2:]) / 4); add = Y
    for i in range(N): F_ = rows[i][3]; f = lambda p, x: (p[0] + x, p[1] + x * .7); rows[i][3] = (f(F_[0], add[i, 0]), f(F_[1], add[i, 1]), f(F_[2], add[i, 2]), (F_[3][0] + add[i, 3], F_[3][1] + add[i, 3] * .6), F_[4], F_[5])
def shoulder(s, W, lift, sc):
    """How far the shoulder goes along with a wrist that wants to be at W (chest space): it drops at rest, rises with a raised arm, comes round to the front for something before his belly, goes back a little for his back."""
    q = _mir(W, s); J = (SHO - rig.CHE) * sc; d = q - J; el = math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]) + 1e-6)); rise = -.010 + .042 * float(sstep(-38, 48, el)) + lift * .0006; fwd = 14. * float(sstep(.02, -.13, d[0])) * float(sstep(.06, -.06, d[1])) - 7. * float(sstep(.02, .14, d[1])); return A([min(rise, .040), fwd])
def seat(S, s, x, sc):
    """Axes of the shoulder bone, its place, and the place of the joint, for a rise and a turn to the front."""
    J = (_mir(form.seat(*x), s) - rig.CHE) * sc; R = rz(-rad(x[1]) * s) @ ry(-rad(x[0] / .040 * 20) * s) @ BONES['shoulder_' + S].R; return R, J - R @ (BONES['shoulder_' + S].R.T @ (_mir(SHO, s) - S_IN[S])), J
PALM_N = 12                                                                                        # so many of the contact points of a hand are the palm, the others the fingers
LIP = .72                                                                                          # how far the elbow hangs when the hand lies on the lip
def pole_of(W, J, s, lip=False):
    """Which way the elbow points when nobody says otherwise: away from the body and down; the nearer the hand is to him the more to the outside, so that the arm lies round the bulb and not in it; to the side when the hand rises; always a little back."""
    if lip: r = unit(A([J[0], J[1] * .8, 0.])); t = LIP - .60 * float(sstep(55, 66, math.degrees(math.atan2(abs(W[0]), -W[1])))) - 1.15 * (1 - float(sstep(-.035, .030, J[2] - W[2]))); return r * math.cos(t) + A([0, .20, -math.sin(t)])          # a hand on the lip: the forearm comes from above, the elbow to the side of it, and higher when he sits low
    m = (W + J) / 2; r = unit(A([m[0], m[1], 0.]) + A([1e-6 * s, 0, 0])); near = 1 - float(sstep(.035, .115, form.bulb((W + rig.CHE)[None])[0])); t = rad((55 - 35 * near) * (1 - .8 * float(sstep(-.03, .12, W[2] - J[2])))); return r * math.cos(t) + A([0, .22 * (1 - near), -math.sin(t)])
ARM_PTS = tuple((x, float(np.interp(x, *form.ARM_R)) - g) for x, g in ((.062, .0172), (.073, .0115), (.084, .0062), (.100, .0018), (.118, .0005), (.136, .0005), (.168, .0020), (UL + FL, .0040)))      # places on the arm that must stay out of the body, with their radius
def arm_place(S, d1, d2, k, x):
    """Point of the arm at the length x of its bones; round the elbow it lies on the soft curve."""
    if x <= UL - form.SOFT: return S + d1 * x * k
    if x >= UL + form.SOFT: return S + (d1 * UL + d2 * (x - UL)) * k
    return form.bent(S, d1, d2, UL * k, FL * k, (x - UL + form.SOFT) / (2 * form.SOFT), form.SOFT * k)[0]
ALONG = np.arange(.050, UL + FL, .012)
ROOT = .088                                                                                        # the skin under his shoulder comes down with it: so far below the joint
def limb(s, row):
    """The whole arm as balls, in chest space: middle and radius. For what swims beside it."""
    d1, d2, H, F_, _, _, J, k = row; Q, r = hand_pts(s, F_); return np.concatenate([A([np.r_[arm_place(J, d1, d2, k, x), np.interp(x, *form.ARM_R)] for x in ALONG]), np.c_[J + (d1 * UL + d2 * FL) * k + Q @ H.T, r], [np.r_[J, ROOT]]])
def hand_pts(s, F_):
    """Palm, knuckles, finger tips and thumb in the axes of the hand bone, for the way the fingers are bent now."""
    S = 'L' if s > 0 else 'R'; Q = [(.008, 0, -.0085, .0255), (.016, .016, -.0060, .0245), (.016, -.016, -.0060, .0245), (.014, 0, .0060, .0255), (.040, 0, .0030, .0245), (0, .012, .0040, .0235), (0, -.012, .0040, .0235), (.030, .012, 0, .0245), (.030, -.013, 0, .0245), (.046, .020, 0, .0185), (.048, -.001, 0, .0195), (.046, -.020, 0, .0180)]; P = [A([-s * y, x, z]) for x, y, z, _ in Q]; R = [q[3] for q in Q]
    for fid, r0, r1, r2 in ((1, .0172, .0170, .0162), (2, .0176, .0174, .0166), (4, .0165, .0162, .0155), (3, .0186, .0184, .0174)):
        ta, tb_ = _loc[f'f{fid}a_{S}'][1], _loc[f'f{fid}b_{S}'][1]; A1, B1 = finger_frames(S, s, fid, F_); o = ta + A1 @ tb_; e = o + (A1 @ B1)[:, 1] * BONES[f'f{fid}b_{S}'].len; P += [(ta + o) / 2, o, o + (e - o) * (1 - .0120 / np.linalg.norm(e - o))]; R += [r0, r1, r2]
    return A(P), A(R)
LID = .0630                                                                                        # radius of a lid, and a little room before it
def flesh(X):
    """Distance to what an arm must not go into: the bulb and both eyes with their lids."""
    return np.minimum(form.bulb(X), np.minimum(*(np.linalg.norm(X - form.EYES[k].c, axis=1) for k in (1, -1))) - LID)
def touching(rows, extra, SC, tol):
    """For many frames at once: does the arm touch the body or the clay deeper than tol? The same places and radii as in push."""
    S, d1, d2, k = A([r[6] for r in rows]), A([r[0] for r in rows]), A([r[1] for r in rows]), A([r[7] for r in rows])[:, None]; P = np.empty((len(rows), len(ARM_PTS) + len(extra[0][2][1]), 3))
    for j, (x, _) in enumerate(ARM_PTS):
        if x <= UL - form.SOFT: P[:, j] = S + d1 * x * k
        elif x >= UL + form.SOFT: P[:, j] = S + (d1 * UL + d2 * (x - UL)) * k
        else: t = (x - UL + form.SOFT) / (2 * form.SOFT); r1, r2 = np.minimum(form.SOFT * k, UL * k * .8), np.minimum(form.SOFT * k, FL * k * .8); E = S + d1 * UL * k; P[:, j] = (1 - t) ** 2 * (E - d1 * r1) + 2 * t * (1 - t) * E + t * t * (E + d2 * r2)
    W = S + (d1 * UL + d2 * FL) * k; P[:, len(ARM_PTS):] = W[:, None] + np.einsum('nij,nkj->nik', A([e[2][0] for e in extra]), A([r[2] for r in rows])); r = np.concatenate([np.tile([b for _, b in ARM_PTS], (len(rows), 1)), A([e[2][1] for e in extra])], 1)
    hit = (flesh((P / A(SC)[:, None] + rig.CHE).reshape(-1, 3)).reshape(r.shape) - r < -tol).any(1); c = np.where([e[1] is not None for e in extra])[0]
    if len(c): X = np.einsum('nij,nkj->nik', P[c], A([extra[i][1][0] for i in c])) + A([extra[i][1][1] for i in c])[:, None]; d = form.bowl(X.reshape(-1, 3)).reshape(len(c), -1) - r[c]; d[:, len(ARM_PTS) + PALM_N:] += A([9. if extra[i][4] >= 1 else .035 * extra[i][4] ** 2 for i in c])[:, None]; hit[c] |= (d < -tol).any(1)
    return hit
def elbow_of(d1, d2, other):
    """To which side the elbow points now; an arm that is nearly straight has none, then it is the other."""
    u = unit(d1 * UL + d2 * FL); e = d1 - u * (d1 @ u); n = float(np.linalg.norm(e)); return e / n if n > .03 else unit(other)
STEP6 = np.r_[np.eye(3), -np.eye(3)] * 1e-3
def push(d1, d2, H, S, sq, q, bowl=None, k=1., hp=None, tol=.0006, lip=0.):
    """Moves an arm out of the body and, when he sits in it, out of the clay. lip: 1 when the hand lies on the lip and its fingers find the clay by themselves (grip), less on the way there and back."""
    give = tol * .85                                                                                # it is only taken back as far as that, so nothing jumps when it begins to touch
    q = elbow_of(d1, d2, q)                                                                          # it starts from the elbow as it is now, not as it was once meant
    for turn_ in range(9):
        E = S + d1 * UL * k; W = E + d2 * FL * k; P = [arm_place(S, d1, d2, k, a) for a, _ in ARM_PTS] + list(W + hp[0] @ H.T); r = np.r_[[b for _, b in ARM_PTS], hp[1]]; P = A(P); X = P / sq + rig.CHE
        f = flesh; d = f(X) - r; worst = np.zeros(3); who = -1; hit = d < -tol
        if hit.any():
            j = int(d.argmin()); g = f(X[j] + STEP6); g = g[:3] - g[3:]; g = g / max(np.linalg.norm(g), 1e-9); g = g if g @ (X[j] - A([0, 0, .27])) > 0 else -g; m = g * -(d[j] + give); worst, who = (m, j) if m @ m > worst @ worst else (worst, who)
        if bowl is not None:
            Rb, tb = bowl; X = P @ Rb.T + tb; d = form.bowl(X) - r; d[len(ARM_PTS) + PALM_N:] += 9. if lip >= 1 else .035 * lip * lip; hit = d < -tol
            if hit.any():
                j = int(d.argmin()); g = form.bowl(X[j] + STEP6); g = g[:3] - g[3:]; g = g / max(np.linalg.norm(g), 1e-9); g = Rb.T @ (g * .5 + A([0, 0, .8])); m = g * -(d[j] + give); worst, who = (m, j) if m @ m > worst @ worst else (worst, who)
        if worst @ worst < 1e-10: break
        if (0 <= who < 6 and turn_ < 5) or (lip > .5 and who < len(ARM_PTS)): d1, d2, _, q, k = ik(S, W, unit(q) + worst * 30); continue                  # the upper arm or the elbow touches: the elbow goes aside, the hand stays where it is
        d1, d2, _, q, k = ik(S, W + worst * 1.05, q + worst * 6)
    return d1, d2, k
# ------------------------------------------------------------------ the stalk as a limb
SN = len(rig.ST) - 1; CHAIN = [f'stalk_{i + 1}' for i in range(SN)] + ['ladle']
_loc = {}
for n_ in NAMES:
    b_ = BONES[n_]; P_ = BONES[b_.parent] if b_.parent else None; _loc[n_] = (b_.R, b_.p) if P_ is None else (P_.R.T @ b_.R, P_.R.T @ (b_.p - P_.p))      # rest place inside the parent
CUP0 = form.CUP - form.TIP
def _rv(v):
    a = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if a < 1e-9: return I3
    x, y, z = v[0] / a, v[1] / a, v[2] / a; c, s = math.cos(a), math.sin(a); C = 1 - c; return A([[c + x * x * C, x * y * C - z * s, x * z * C + y * s], [y * x * C + z * s, c + y * y * C, y * z * C - x * s], [z * x * C - y * s, z * y * C + x * s, c + z * z * C]])
def chain_fk(q, sz=1.):
    """Frames of the stalk in chest space for the bends q (SN + 1 rows: about x, along, about z)."""
    R, p = I3, np.zeros(3); out = []
    for i, n in enumerate(CHAIN):
        L, t = _loc[n]; t = t * sz if i == 0 else t; p = p + R @ t; R = R @ L @ _rv(q[i]); out.append((R, p))
    return out
def cup_of(fr): R, p = fr[-1]; return p + R @ CUP0, R[:, 2]
_free = [(i, k) for i in range(SN) for k in (0, 2)] + [(SN, 0), (SN, 1)]
def _right(v):
    """How a change of a rotation vector turns the body, in its own axes."""
    a = math.sqrt(v @ v); K = A([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return I3 - .5 * K if a < 1e-5 else I3 - (1 - math.cos(a)) / a ** 2 * K + (a - math.sin(a)) / a ** 3 * K @ K
def _jac(q, sz):
    fr = chain_fk(q, sz); c0, u0 = cup_of(fr); J = np.zeros((6, len(_free))); G_ = [R @ _right(q[i]) for i, (R, _) in enumerate(fr)]
    for j, (i, k) in enumerate(_free): w = G_[i][:, k]; J[:3, j] = np.cross(w, c0 - fr[i][1]); J[3:, j] = np.cross(w, u0)
    return c0, u0, J
_, _, J0 = _jac(np.zeros((SN + 1, 3)), 1.); _pin = np.linalg.pinv(J0[:3, :2 * SN], rcond=.08)
WGT = A([1.6 if i < 2 else 1. for i, k in _free[:2 * SN]] + [.55, .55]); _I, _K = A([i for i, _ in _free], int), A([k for _, k in _free], int); BENDMAX = np.where(_I < SN, .62, .95)
def reach(q0, goal, up, sz, ref=None, hold=.00035, level=.10):
    """Bends of the stalk that bring the cup to `goal` (chest space) with its opening towards `up`. Starts at q0; of all ways to get there it takes the one nearest to the shape `ref` it hangs in by itself."""
    ref = q0 if ref is None else ref; q = q0.copy(); far = np.linalg.norm(goal - cup_of(chain_fk(q, sz))[0]); r = ref[_I, _K]
    for it in range(40):
        c, u, J = _jac(q, sz); d = goal - c; m = np.linalg.norm(d); d = d * min(1., .12 / max(m, 1e-9)); e = np.r_[d, np.clip(up - u, -.6, .6) * level]; J[3:] *= level; x = q[_I, _K]; free = np.ones(len(x), bool)
        for _ in range(3):                                                                              # a bend at its limit stays there, the others take over
            Jf = J[:, free]; H = Jf.T @ Jf + np.diag(hold * WGT[free] + 2e-4); dq = np.zeros(len(x)); dq[free] = np.linalg.solve(H, Jf.T @ e + hold * WGT[free] * (r - x)[free]); y = x + dq; bad = free & ((y > BENDMAX) | (y < -BENDMAX)) & (np.abs(x) > BENDMAX - 1e-6)
            if not bad.any(): break
            free &= ~bad
        dq *= min(1., .30 / max(np.abs(dq).max(), 1e-9)); y = np.clip(x + dq, -BENDMAX, BENDMAX); q[_I, _K] = y
        if np.abs(y - x).max() < 1.5e-4: break
    return q, float(np.linalg.norm(goal - cup_of(chain_fk(q, sz))[0]))
CUPS = (parts.ladle_points(.016) - BONES['ladle'].p) @ BONES['ladle'].R                                    # the whole ladle, neck and rim included, in its own axes
PUFF = .0045                                                                                        # his cheeks swell with a smile: ladle and stalk keep so far from the plain form
def clear(q, sz, sq, bowl):
    """Moves the ladle out of the bulb and out of the clay; returns the bends unchanged when it is free."""
    q0 = q
    for _ in range(5):
        fr = chain_fk(q, sz); R, p = fr[-1]; X = p + CUPS @ R.T; worst = None
        f = lambda Y: form.bulb(Y / sq + rig.CHE) - PUFF; d = f(X); j = int(d.argmin())
        if d[j] < -.0015: g = A([f(X[j][None] + e)[0] - f(X[j][None] - e)[0] for e in np.eye(3) * 1e-3]); g = g / max(np.linalg.norm(g), 1e-9); g = g if g @ (X[j] - A([0, 0, min(X[j][2], .02)])) > 0 else -g; worst = g * (-d[j] + .0010)
        if bowl is not None:
            Rb, tb = bowl; h = lambda Y: form.bowl(Y @ Rb.T + tb); d = h(X); j = int(d.argmin())
            if d[j] < -.0015: g = A([h(X[j][None] + e)[0] - h(X[j][None] - e)[0] for e in np.eye(3) * 1e-3]); g = g / max(np.linalg.norm(g), 1e-9); g = Rb.T @ (Rb @ g * .6 + A([0, 0, .7])); m = g * (-d[j] + .0010); worst = m if worst is None or m @ m > worst @ worst else worst
        if worst is None: break
        c, u = cup_of(fr); q, _ = reach(q, c + worst, u, sz, q0)
    return q
_stem = [(i, u, float(form.radius(rig.ST[i] * (1 - u) + rig.ST[i + 1] * u))) for i in range(3, SN) for u in (0., .5)] + [(SN, 0., float(form.radius(rig.ST[SN])))]      # joint, way to the next one, thickness
def beside(q, sz, sq):
    """Bends the stalk round the bulb while the ladle stays where it is; returns the bends unchanged when nothing touches."""
    f = lambda Y: form.bulb(Y / sq + rig.CHE) - PUFF * .6; goal = None
    for _ in range(20):
        c, u, J = _jac(q, sz); fr = chain_fk(q, sz); X = A([fr[i][1] if not w else fr[i][1] * (1 - w) + fr[i + 1][1] * w for i, w, _ in _stem]); deep = A([r for *_, r in _stem]) - f(X)
        if goal is None: goal = c, u
        if deep.max() < .0020 and np.linalg.norm(goal[0] - c) < .0012: break
        hit = np.where(deep > -.0020)[0]
        G_ = [R @ _right(q[i]) for i, (R, _) in enumerate(fr)]; rows, want = [J[:3], J[3:] * .2], [goal[0] - c, (goal[1] - u) * .2]
        E = np.r_[np.eye(3), -np.eye(3)] * 1e-3; D = f((X[hit][:, None] + E).reshape(-1, 3)).reshape(len(hit), 6); D = D[:, :3] - D[:, 3:]; D = D / np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-9)
        for g, h in zip(D, hit):
            w = np.zeros(len(_free))
            for j, (i, k) in enumerate(_free):
                if i <= _stem[h][0]: w[j] = g @ np.cross(G_[i][:, k], X[h] - fr[i][1])
            rows.append(w[None]); want.append([min(deep[h] + .0010, .03)])
        M = np.vstack(rows); e = np.concatenate(want); x = q[_I, _K]; free = np.ones(len(x), bool)
        for _ in range(4):                                                                              # a bend at its limit stays there, the others take over
            Mf = M[:, free]; dq = np.zeros(len(x)); dq[free] = np.linalg.solve(Mf.T @ Mf + np.diag(WGT[free]) * 3e-4, Mf.T @ e); y = x + dq; bad = free & ((y > BENDMAX) | (y < -BENDMAX)) & (np.abs(x) > BENDMAX - 1e-6)
            if not bad.any(): break
            free &= ~bad
        dq *= min(1., .25 / max(np.abs(dq).max(), 1e-9)); q = q.copy(); q[_I, _K] = np.clip(x + dq, -BENDMAX, BENDMAX)
    return q
# ------------------------------------------------------------------ from acting to bones
def solve(c):
    if c.loop:                                                                                          # a loop has always been running: what happened late in it still holds at its beginning
        for S, _ in SIDES: c.arms[S] = c.arms[S][:1] + [(e[0] - c.n, *e[1:]) for e in c.arms[S][1:]] + c.arms[S][1:]
        c.faces = c.faces[:1] + [(e[0] - c.n, *e[1:]) for e in c.faces[1:]] + c.faces[1:]; c.looks = [(e[0] - c.n, *e[1:]) for e in c.looks] + c.looks
    else:                                                                                               # his eyes come back before the move is over
        c.looks.sort(key=lambda e: e[0])
        if c.looks and any(c.looks[-1][1:3]): f = min(max(c.looks[-1][0] + c.looks[-1][3] + 4, c.n - 15), c.n - 6); c.looks.append((f, 0, 0, 6))
    n = c.n; ch = {k: c.curve(k) for k in CHAN}; N = n + 1; t = np.arange(N) / FPS; rep = dict(miss=[], reach=[], push=0., gaze=[0., 0.], stretch=(0., 0, ''), leg=(0., 0, ''), off=[])      # gaze, stretch, leg: what the acting asks for, before the solver holds it back; off: how far a hand that has arrived is from the place its pose gives
    # where he is
    root = np.zeros((N, 3)); air = np.zeros(N); plant = {S: np.zeros((N, 3)) for S, _ in SIDES}; under = {S: np.zeros(N) for S, _ in SIDES}
    for i in range(N):
        p = A(HOME[c.start]['root'], float)
        for f0, f1, a, b, kind in c.moves:
            if i <= f0: break
            w = min(1., (i - f0) / (f1 - f0))
            if kind == 'jump': T = (f1 - f0) / FPS; s = w * T; p = a + (b - a) * w; p[2] += .5 * G * s * (T - s)
            else: p = a + (b - a) * ease(w, kind)
        root[i] = p
    root += np.stack([ch['X'], ch['Y'], ch['Z']], 1); yaw = ch['yaw']
    for S, s in SIDES:                                                                                  # feet: planted, stepping or in the air
        for i in range(N):
            base = A(HOME[c.start]['root'], float); y0 = HOME[c.start]['yaw']; ev = []
            for f0, f1, feet in c.airs: ev.append((f1, 'land', f1))
            q = base + rz(rad(ch['yaw'][0])) @ (FOOT0[S]); yw = ch['yaw'][0]; done = 0
            seq = sorted([(f0, 0, ('jump', f0, f1)) for f0, f1, _ in c.airs] + [(f, 1, ('step', f, tt, d, yy, h)) for f, tt, d, yy, h in c.steps[S]], key=lambda e: e[:2])
            for _, _, e in seq:
                if e[0] == 'jump' and i > (e[1] + e[2]) / 2: j = min(e[2], n); land = next(m[3] for m in c.moves if m[1] == e[2]); q = land + rz(rad(yaw[j])) @ FOOT0[S]; yw = yaw[j]
                if e[0] == 'step' and i > e[1]:
                    _, f, tt, d, yy, h = e; w = min(1., (i - f) / tt); e_ = ease(w, 'io'); j = min(f + tt, n); goal = A([root[j, 0], root[j, 1], base[2] if not c.airs else q[2] - FOOT0[S][2]]) + rz(rad(yy)) @ (FOOT0[S] + _mir(d, 1)); q2 = q + (goal - q) * e_; q2[2] = q[2] + (goal[2] - q[2]) * e_ + h * math.sin(math.pi * w) ** 1.0; yw = yw + (yy - yw) * e_; q = q2
            plant[S][i] = q; under[S][i] = yw
    for f0, f1, feet in c.airs:
        for i in range(N): air[i] = max(air[i], sstep(f0 - .5, f0 + 2.5, i) * (1 - sstep(f1 - 2.5, f1 + .2, i)))
    set_ = np.zeros(N)
    for f0, f1, t_ in c.limps:                                                                          # when they stand again they come down from above, they are not dragged over the table
        for i in range(N): air[i] = max(air[i], sstep(f0, f0 + t_, i) * (1 - sstep(f1 - t_, f1, i))); w, v = sstep(f1 - t_, f1, i), sstep(f0, f0 + t_, i); set_[i] = max(set_[i], .064 * w * (1 - w), .050 * v * (1 - v))
    # the bowl; whoever sits in it moves with it
    Rb = A([lean(ch['bfwd'][i], ch['bside'][i], ch['byaw'][i]) for i in range(N)]); tb = np.stack([ch['bX'], ch['bY'], ch['bZ']], 1)
    for i in range(N):                                                                                  # it leans on the edge of its foot ring
        a = Rb[i][:, 2]; h = math.hypot(a[0], a[1])
        if h > 1e-6: e = A([a[0], a[1], 0]) / h * .142; tb[i] += e - Rb[i] @ e
    ride = np.clip(ch['ride'], 0, 1) if c.start != 'table' or c.end != 'table' else np.zeros(N); Rr = A([unquat(slerp(A([0, 0, 0, 1.]), quat(Rb[i]), ride[i])) for i in range(N)]); tr = tb * ride[:, None]
    root = np.einsum('ijk,ik->ij', Rr, root) + tr
    for S, s in SIDES: plant[S] = np.einsum('ijk,ik->ij', Rr, plant[S]) + tr
    # bulb and chest
    sq = ch['sq'] * (1 + .008 * ch['breath'] * np.sin(2 * math.pi * t * _breath(c) + .0) * _win(N, c.loop)); Rp, tp, Rc, tc, Rm = [], [], [], [], []
    for i in range(N):
        s_ = A([1 / math.sqrt(sq[i]), 1 / math.sqrt(sq[i]), sq[i]]); M = Rr[i] @ rz(rad(yaw[i])); Rm.append(M); R = M @ lean(ch['fwd'][i], ch['side'][i], ch['tw'][i]); foot = A([0, 0, .052 + form.UP]); low = (rig.PEL - foot) * s_ + foot
        p = root[i] + M @ (low + A([ch['px'][i], ch['py'][i], ch['pz'][i]]) + (lean(ch['fwd'][i], ch['side'][i], 0) @ A([0, 0, .055]) - A([0, 0, .055]))); Rp.append(R); tp.append(p); C = R @ lean(ch['cf'][i], ch['cs'][i], ch['ct'][i]); Rc.append(C); tc.append(p + R @ ((rig.CHE - rig.PEL) * s_))
    Rp, tp, Rc, tc, Rm = map(A, (Rp, tp, Rc, tc, Rm)); SC = np.stack([1 / np.sqrt(sq), 1 / np.sqrt(sq), sq], 1)
    # broth
    wet = np.exp(-((tc[:, :2] - tb[:, :2]) ** 2).sum(1) / .12); run = N - 1 if c.loop else 0
    def lag(x, hz, damp):
        if c.loop: x2 = np.concatenate([x[:-1] - x[0] + x[0], x]); y = spring(np.concatenate([x[:-1], x]), hz, damp)[N - 1:]
        else: y = spring(x, hz, damp)
        L = x - y; L = L if c.loop else L * _fade(N)[:, None]; return L
    push_ = (tc - tb) - (tc - tb)[0]; slo = lag(tb * 1. + push_ * A([.35, .35, 0]) * wet[:, None], 1.9, .10); tiltx, tilty = np.clip(slo[:, 0] * 95, -11, 11), np.clip(slo[:, 1] * 95, -11, 11)
    # stalk: what the ladle would do if it hung on rigidly, against a weight on a spring
    cup = A([tc[i] + Rc[i] @ ((form.CUP - rig.CHE) * A([1, 1, SC[i, 2]])) for i in range(N)]); L = lag(cup, 2.35, .20); q_sp = []
    for i in range(N):
        d = -(Rc[i].T @ L[i]) * .78; m = np.linalg.norm(d); d = d * (.17 * math.tanh(m / .17) / m) if m > 1e-9 else d; d = d + A([ch['sts'][i], -ch['stf'][i], 0]); v = _pin @ d; q = np.zeros((SN + 1, 3)); q[:SN, 0], q[:SN, 2] = v[::2], v[1::2]; q_sp.append(q)
    q_sp = A(q_sp); lagged = q_sp.copy()                                                               # the bend runs down the stalk, the tip comes last
    for j in range(SN):
        s_ = np.arange(N) - j * .45; s_ = s_ % (N - 1) if c.loop else np.clip(s_, 0, N - 1); a = np.floor(s_).astype(int); b = np.minimum(a + 1, N - 1); w = (s_ - a)[:, None]; lagged[:, j] = q_sp[a, j] * (1 - w) + q_sp[b, j] * w
    chains = []; prevs = {}
    for i in range(N):
        q = lagged[i]; 
        # the ladle keeps half of its level: the knuckle gives a little
        fr = chain_fk(q, SC[i, 2]); u = Rc[i] @ fr[-1][0][:, 2]; ax = np.cross(u, [0, 0, 1.]); an = math.asin(min(1, np.linalg.norm(ax)))
        if an > 1e-4: ax = fr[-1][0].T @ (Rc[i].T @ (ax / np.linalg.norm(ax))); q = q.copy(); q[SN] = q[SN] + ax * min(an * .62, .62)
        mix = q
        on = [j for j, e in enumerate(c.ladles) if e[0] <= i]; first = max([j for j in on if i - c.ladles[j][0] >= max(c.ladles[j][2], 1e-6)], default=0)
        for j in on[first:]:                                                                            # what came before the last finished move no longer counts
            f, p, t_, space, up, kind, wag = c.ladles[j]; prev = prevs.get(j)
            w = ease((i - f) / max(t_, 1e-6), kind); aim = q
            if p is not None:
                P = p + wag(i - f) if wag else p; P = P - rig.CHE if space == 'chest' else Rc[i].T @ ({'bowl': Rb[i] @ P + tb[i], 'miso': Rm[i] @ P + root[i], 'world': P}[space] - tc[i])
                if prev is None:                                                                          # the first time it goes there step by step, over his head and not through it
                    a0, u0 = cup_of(chain_fk(mix, SC[i, 2])); prev = mix; U_ = Rc[i].T @ (A([0, 0, 1.]) if np.isscalar(up) else unit(A(up, float)))
                    for s_ in np.linspace(.1, .9, 9): prev, _ = reach(prev, a0 + (P - a0) * s_ + A([0, 0, .06 * math.sin(math.pi * s_)]), unit(u0 * (1 - s_) + U_ * s_ + A([1e-3, -2e-3, 0])), SC[i, 2], q)
                aim, off = reach(prev, P, Rc[i].T @ (A([0, 0, 1.]) if np.isscalar(up) else unit(A(up, float))), SC[i, 2], q)
                prevs[j] = aim
                if w >= .99 and j == on[-1]: rep['reach'].append((i, round(off, 4)))
            mix = aim if w >= 1 else mix * (1 - w) + aim * w
        chains.append(mix)
    if c.ladles:
        raw = A(chains); free_ = lambda q, i: beside(clear(q, SC[i, 2], SC[i], (Rb[i].T @ Rc[i], Rb[i].T @ (tc[i] - tb[i])) if wet[i] > .1 else None), SC[i, 2], SC[i]); fix = A([free_(free_(free_(raw[i], i), i), i) for i in range(N)]) - raw
        for _ in range(3): Y = fix.copy(); Y[1:-1] = (fix[:-2] + 2 * fix[1:-1] + fix[2:]) / 4; fix = np.where(np.abs(Y) > np.abs(fix), Y, .5 * Y + .5 * fix)
        chains = list(raw + fix)
    chains = [(q, chain_fk(q, SC[i, 2])) for i, q in enumerate(chains)]
    # arms
    armout = {}; rep['limit'] = []
    for S, s in SIDES:
        rows, extra, want, slid, meant = [], [], [], {}, []; delay = 1.6
        def goal(p, i, wag=None, f=0):
            if callable(p.get('at')): p = {**p, **p['at'](i)}
            if 'az' in p: p = rim_reach(p, i)
            sc = SC[i]; pos, fd, bd = (_mir(p[k], s) for k in ('p', 'f', 'b')); pole = None if p.get('pole') is None else _mir(p['pole'], s)
            if wag:
                what, amp, hz, dur = wag; w = _win2(i - f, dur); x = math.sin(2 * math.pi * hz * (i - f) / FPS) * amp * w
                if what == 'wave': T = turn(bd, rad(x) * s); fd = T @ fd; pos = pos + (T - I3) @ (fd * .05)
                elif what == 'beckon': T = turn(np.cross(fd, bd), rad(x) * s); fd, bd = T @ fd, T @ bd
                elif what == 'nod': T = turn(np.cross(fd, bd), rad(x)); fd, bd = T @ fd, T @ bd
                else: pos = pos + _mir(A(what, float), s) * x
            if p['space'] == 'chest': W = (pos - rig.CHE) * sc
            else: Rs, ts = {'bowl': (Rb[i], tb[i]), 'miso': (Rm[i], root[i]), 'world': (I3, np.zeros(3))}[p['space']]; W = Rc[i].T @ (Rs @ pos + ts - tc[i]); fd, bd = Rc[i].T @ Rs @ fd, Rc[i].T @ Rs @ bd
            return W, rig.frame(fd, bd), pole, p.get('el', 0.) * s, p.get('sh', 0.), p
        def rim_reach(p, i):
            """A hand that lies on the lip slides along it when he leans away or comes too near; it neither stretches nor lets go nor folds up."""
            def far(az):
                q_ = rimhold(az, **p['how']); M_ = Rc[i].T @ Rb[i]; W_ = Rc[i].T @ (Rb[i] @ _mir(q_['p'], s) + tb[i] - tc[i]); H_ = rig.frame(M_ @ _mir(q_['f'], s), M_ @ _mir(q_['b'], s)); J_ = seat(S, s, shoulder(s, W_, p.get('sh', 0.), SC[i]), SC[i])[2]; X_ = W_
                for _ in range(2): a_, b_, _, _, _ = ik(J_, X_, pole_of(X_, J_, s, True)); X_ = W_ + (H_ - natural(s, a_, b_, H_)[2]) @ A([0, .036, -.0235])                       # with the wrist at its stop the arm ends elsewhere
                d_ = float(np.linalg.norm(X_ - J_)); return max(d_ - (UL + FL) * .960, NEAR + .006 - d_)
            f0 = far(p['az'])
            if f0 <= 0: return p
            best, hi, was = p['az'], 1e9, slid.get(p['az'], 0)
            for sg in (1, -1):
                a0, x0 = 0., f0
                for d in (6, 13, 21, 30, 40):
                    if hi < a0: break
                    x = far(p['az'] + sg * d)
                    if x <= 0:
                        d = a0 + (d - a0) * x0 / (x0 - x); m_ = d + (10 if was == -sg else 0)                  # it does not change its mind on the way
                        if m_ < hi: best, hi, slid[p['az']] = p['az'] + sg * d, m_, sg
                        break
                    if x < x0: a0, x0 = d, x
            return {**p, **rimhold(best, **p['how'])}
        for i in range(N):
            st, came, lies = None, False, False                                                             # came: the hand leaves the lip; lies: it goes to the lip or lies there
            for f, p, t_, kind, wag in c.arms[S]:
                if i < f: break
                came = bool(st) and lies
                W, H, pole, el, sh, p = goal(p, i, wag, f); w = 1. if t_ <= 0 else ease((i - f) / t_, kind); wh = 1. if t_ <= 0 else ease((i - f - delay * .5) / max(t_, 7), 'io'); wf = 1. if t_ <= 0 else ease((i - f - delay * 1.4) / t_, kind)
                sh_ = shoulder(s, W, sh, SC[i]); J = seat(S, s, sh_, SC[i])[2]; d1, d2, miss, q, k = ik(J, W, pole if pole is not None else pole_of(W, J, s, p['space'] == 'bowl'), el); on = lies = 'az' in p; wf = wf if t_ <= 0 or came == lies else ease((i - f) / (t_ * .55)) if came else ease((i - f - t_ * .5) / (t_ * .6)); ask = float(np.linalg.norm(W - J)) / (UL + FL), W
                n1, n2, Hn = natural(s, d1, d2, H)
                if p['space'] == 'bowl':                                                              # a wrist at its stop turns the hand: the palm stays on the lip all the same
                    for _ in range(3): W_ = W + (H - Hn) @ A([0, .036, -.0235]); d1, d2, miss, q, k = ik(J, W_, pole if pole is not None else pole_of(W_, J, s, True), el); n1, n2, Hn = natural(s, d1, d2, H)
                hw = wrist_of(s, n1, n2, Hn)
                if st is None or (w >= 1 and wf >= 1 and wh >= 1): st = (n1, bend_of(s, n1, n2), hw, HAND[p['hand']], miss, sh_, q, on, 1., k)
                else:
                    jn = bend_of(s, n1, n2); b1 = arc(st[0], n1, w); jb = (st[1][0] + (jn[0] - st[1][0]) * w, st[1][1] + (jn[1] - st[1][1]) * w); b2 = bones_of(s, b1, *jb)
                    if (st[7] or on) and 0 < w < 1:                                                             # a hand that leaves the lip or comes to it goes over it, not through it
                        V0, V1 = (st[0] * UL + bones_of(s, st[0], *st[1]) * FL) * st[9], (d1 * UL + d2 * FL) * k; up_ = Rc[i].T[:, 2] * min(.034, .34 * float(np.linalg.norm(V1 - V0))) * math.sin(math.pi * w) ** 1.4; b1, b2, _, _, _ = ik(np.zeros(3), (b1 * UL + b2 * FL) + up_, elbow_of(b1, b2, unit(st[6] * (1 - w) + q * w + 1e-6)), 0.); b1, b2, _ = natural(s, b1, b2, hand_of(s, b1, b2, 0, A([0, 1., 0]))); jb = bend_of(s, b1, b2)
                    st = (b1, jb, (st[2][0] + (hw[0] - st[2][0]) * max(0, wh), arc(st[2][1], hw[1], max(0, wh))), fingers(st[3], HAND[p['hand']], max(0, wf)), miss * w, st[5] + (sh_ - st[5]) * w, unit(st[6] * (1 - w) + q * w + 1e-6), on or (st[7] and w < 1), w, st[9] + (k - st[9]) * w)
            d1, d2, H, F_, miss, sh_, q, on, w, k = st; d2 = bones_of(s, d1, *d2); Rs_, inn, J = seat(S, s, sh_, SC[i]); steady = on and w >= .999; on = float(lies) if w >= .999 else 1. if lies and came else float(lies if w > .5 else came) * float(np.clip(1.15 - 4.6 * w * (1 - w), 0, 1))
            if miss > .004 and w >= .999: rep['miss'].append((S, i, round(miss, 4)))
            if w >= .999: rep['stretch'] = max(rep['stretch'], (ask[0], i, S))
            W0 = J + (d1 * UL + d2 * FL) * k; H = hand_of(s, d1, d2, *H); d1, d2, H2 = natural(s, d1, d2, H); hp = hand_pts(s, F_)
            clay = (Rb[i].T @ Rc[i], Rb[i].T @ (tc[i] - tb[i])) if math.hypot(tc[i][0] - tb[i][0], tc[i][1] - tb[i][1]) < .92 else None
            meant.append((d1, d2))
            for _ in range(1 if steady else 0):                                                          # what moves is led round what is in the way further down, all frames together
                o1, o2 = d1, d2; d1, d2, k = push(d1, d2, H2, J, SC[i], q, clay, k, hp, tol=.0014 if steady else .0006, lip=on)
                if abs(d1 - o1).max() + abs(d2 - o2).max() > 1e-6: d1, d2, H2 = natural(s, d1, d2, H2)
                if abs(d1 - o1).max() + abs(d2 - o2).max() < 1e-4: break
            off = float(np.linalg.norm(J + (d1 * UL + d2 * FL) * k - W0)); rep['push'] = max(rep['push'], off); bent = math.degrees(math.acos(np.clip((np.trace(H2.T @ H) - 1) / 2, -1, 1)))
            if w >= .999 and (off > .012 or bent > 12): rep['limit'].append((S, i, round(off, 3), round(bent)))
            rows.append([d1, d2, H2, F_, Rs_, inn, J, k]); extra.append((q, clay, hp, steady, on)); want.append(ask[1] if w >= .999 else None)
        raw_ = [(r_[0], r_[1]) for r_ in rows]
        for k in (0, 1):                                                                                # evens what the pushing left rough
            X = A([r[k] for r in rows])
            for _ in range(2): Y = X.copy(); Y[1:-1] = (X[:-2] + 2 * X[1:-1] + X[2:]) / 4; X = Y
            for i in range(N): rows[i][k] = unit(X[i])
        set_l, idle, act, TURNS = [None] * N, np.zeros(N, bool), np.zeros(N), 26                           # set_l: the arm as the limits last left it; idle: nothing to do there; act: where it had to give way
        for turn_ in range(TURNS):                                                                      # like a rubber band round the clay and the belly: push out and smooth in turn, only near the places that touch, and less and less smooth, so the last word is a correct place. Holds stay as posed
            todo = np.where(~idle)[0]; hits = dict(zip(todo, touching([rows[i] for i in todo], [extra[i] for i in todo], [SC[i] for i in todo], .0016)))
            for i in todo:
                r = rows[i]; q, clay, hp, hold, lip = extra[i]; was = set_l[i] or raw_[i]
                a_, b_, r[7] = push(r[0], r[1], r[2], r[6], SC[i], q, clay, r[7], hp, tol=.0016, lip=lip) if hits[i] else (r[0], r[1], r[7]); way = abs(a_ - r[0]).max() + abs(b_ - r[1]).max(); act[i] = max(act[i], way > 1e-3)
                if abs(a_ - was[0]).max() + abs(b_ - was[1]).max() > 1e-6: a_, b_, r[2] = natural(s, a_, b_, r[2])      # the limits are soft: asked twice they give twice, so an arm that is free is left alone
                if hits[i] and turn_ >= TURNS - 3:                                                       # at the end the limits of the joints and the clay have to agree
                    for _ in range(5):
                        a0, b0 = a_, b_; a_, b_, r[7] = push(a_, b_, r[2], r[6], SC[i], q, clay, r[7], hp, tol=.0016, lip=lip)
                        if abs(a_ - a0).max() + abs(b_ - b0).max() < 1e-5: break
                        a_, b_, r[2] = natural(s, a_, b_, r[2])
                set_l[i] = (a_, b_); r[0], r[1] = a_, b_; idle[i] = way <= 1e-6
            if idle.all() or turn_ == TURNS - 1 or not act.any(): break
            near_ = np.convolve(act, np.r_[np.linspace(.12, 1, 8), np.linspace(1, .12, 8)[1:]])[7:7 + N].clip(0, 1) * min(1, (TURNS - 1 - turn_) / 9)
            for k in (0, 1):
                X = A([r[k] for r in rows]); Y = X.copy(); Y[1:-1] = X[1:-1] + ((X[:-2] - 2 * X[1:-1] + X[2:]) / 4 + .12 * (A([m_[k] for m_ in meant])[1:-1] - X[1:-1])) * near_[1:-1, None]          # and it always wants to go back to where the arm was meant to be
                for i in np.where(abs(Y - X).max(1) > 1e-6)[0]: rows[i][k] = unit(Y[i]); idle[i] = False
        grip(S, s, rows, [(Rb[i].T @ Rc[i], Rb[i].T @ (tc[i] - tb[i])) for i in range(N)])
        armout[S] = rows; rep['off'] += [(S, i, float(np.linalg.norm(r[6] + (r[0] * UL + r[1] * FL) * r[7] - W0))) for i, (r, W0) in enumerate(zip(rows, want)) if W0 is not None]
    # face
    fc = [_fold(c.faces, i, mixface, None) for i in range(N)]; gz = []
    for i in range(N):
        g = (0., 0.)
        for f, a, b, t_ in c.looks:
            if i < f: break
            w = ease((i - f) / max(t_, 1e-6), 'io'); g = (g[0] + (a - g[0]) * w, g[1] + (b - g[1]) * w)
        gz.append(g); rep['gaze'] = [max(a, abs(b)) for a, b in zip(rep['gaze'], g)]
    shut = np.zeros(N)
    for f in c.blinks:
        for d, v in ((-1, .45), (0, 1.), (1, 1.), (2, .72), (3, .30), (4, .08)):
            if 0 <= f + d < N: shut[f + d] = max(shut[f + d], v)
    out = {b: [np.zeros((N, 3)), np.zeros((N, 4)), np.ones((N, 3))] for b in NAMES}; world = {}
    def put(i, b, R, p, s=None): out[b][0][i] = p; out[b][1][i] = quat(R); s is not None and out[b][2].__setitem__(i, s)
    beanw = _bean(c, N, chains, armout, Rc, tc, Rb, tb, slo)
    def held(i, S, o):
        s = 1 if S == 'L' else -1; d1, d2, H, F_, sh, inn, SHOp, k_ = armout[S][i]; Rh = Rc[i] @ H; return tc[i] + Rc[i] @ (SHOp + (d1 * UL + d2 * FL) * k_) + Rh @ A([-s * o[1], o[0], o[2]]), Rh
    fl = _floats(c, N, slo, tc, tb, Rb, Rc, SC, t, [(tc[i] + Rc[i] @ chains[i][1][-1][1], Rc[i] @ chains[i][1][-1][0]) for i in range(N)], held, [np.concatenate([np.c_[(tc[i] + b_[:, :3] @ Rc[i].T - tb[i]) @ Rb[i], b_[:, 3]] for S, s in SIDES for b_ in [limb(s, armout[S][i])]]) for i in range(N)], lambda i: (tc[i] + Rc[i] @ (form.MOUTH - form.MOUTH_N * .012 - rig.CHE), Rc[i]), beanw[1])
    for i in range(N):
        sc = SC[i]; M = Rm[i]; put(i, 'ground', I3, np.zeros(3)); put(i, 'miso', M, root[i]); put(i, 'pelvis', M.T @ Rp[i], M.T @ (tp[i] - root[i])); put(i, 'belly', I3, np.zeros(3), sc); put(i, 'chest', Rp[i].T @ Rc[i], Rp[i].T @ (tc[i] - tp[i])); put(i, 'torso', I3, np.zeros(3), sc); put(i, 'face', I3, (rig.FACE - rig.CHE) * sc, sc)
        f = fc[i]; gx = float(np.clip(gz[i][0], -LIMITS['gaze'][0], LIMITS['gaze'][0])); gy = float(np.clip(gz[i][1], -LIMITS['gaze'][1], LIMITS['gaze'][1]))
        for j, (S, s) in enumerate(SIDES):
            e = EYES_[S]; big = f['eye']; up, lo, roll = f['up'][j], f['lo'][j], f['roll'][j]; op = up - lo; up2 = up + gy * (.50 if gy > 0 else .30) * min(1, max(op, 0) / 60); lo2 = lo + gy * .30 * min(1, max(op, 0) / 60); close = min(-12., up) if up > -12 else up; k = shut[i]; up2 = up2 + (close - up2) * k; lo2 = lo2 + (close - .5 - lo2) * k; lo2 = min(lo2, up2 - .4)
            deep = SHUT + (1 - SHUT) * sstep(2, 52, up2 - lo2)                                       # a shut eye sinks back and keeps its outline: the lid lies in the face, it is no ball with skin over it
            put(i, 'socket_' + S, e.M, e.c - rig.FACE - e.M[:, 1] * EYE_IN * (1 - deep) * big, form.EYE_SQ * big * A([1, deep, 1])); put(i, 'eye_' + S, rz(rad(gx - 6 * s)) @ rx(-rad(gy)), np.zeros(3)); pp = f['pup'] * ch['pup'][i]; put(i, 'pupil_' + S, I3, np.zeros(3), A([pp, 1., pp]))
            roll += unlean(up2, s); put(i, 'lid_up_' + S, ry(rad(roll * s)) @ rx(-rad(up2)), np.zeros(3)); put(i, 'lid_lo_' + S, ry(rad(roll * s)) @ rx(-rad(lo2)), np.zeros(3))
            p, R = rig.brow_place((rig.BROW_A - f['bx'] * 230) * s, rig.BROW_Z + f['bz'] + (f['bz2'] if s > 0 else 0) - .006 * k); put(i, 'brow_' + S, R @ ry(rad(f['br'][j] * s)), p - rig.FACE)
        lips = LIP_INV @ A([lip_place(f, *rig.LIPS[b]) - LIP0[b] for b in rig.LOOP])
        for b, d in zip(rig.LOOP, lips): put(i, b, rig.MF, LIP0[b] + d - rig.FACE)
        for S, s in SIDES:                                                                             # a smile lifts the cheeks and lets them swell, a wide mouth pulls them down, a pout fills them
            b = BONES['cheek_' + S]; j = 0 if s > 0 else 1; joy = float(np.clip(f['c'] * f['w'] / .012, -.7, 1.15)); full = f['r'] * max(0., f['p'] / .0085); put(i, 'cheek_' + S, b.R, b.p - rig.FACE + b.R @ A([0, -(.0045 * max(joy, 0) + .0075 * full), .0085 * joy - .16 * f['o']]), A([1 + .10 * max(joy, 0) + .10 * full] * 3))
        o = f['o'] * (1 if f['o'] > 0 else 0); put(i, 'mouth', rig.MF, form.MOUTH - rig.FACE + rig.MF @ A([f['s'], 0, (f['u'] - .5) * o]), A([f['w'], 1., .25 + o * 32])); tg = f['tongue']; kz = .25 + o * 32; ks = .40 + .60 * min(1, tg); put(i, 'tongue', I3, A([0, .027 - .012 * max(0, tg - 1), (-o * .5 - .0030 + .0050 * min(1, tg)) / kz]), A([ks / f['w'], ks, ks / kz]))
        q, fr = chains[i]
        for j, b in enumerate(CHAIN): R0, t0 = _loc[b]; put(i, b, R0 @ _rv(q[j]), t0 * (sc if j == 0 else 1.))
        Rl, tl = Rc[i] @ fr[-1][0], tc[i] + Rc[i] @ fr[-1][1]; put(i, 'bean', Rl.T @ beanw[0][i], Rl.T @ (beanw[1][i] - tl))
        lv = float(np.clip(ch['fill'][i], 0, 1)); hz_ = -.044 + .036 * lv; rr = (1 - (abs(hz_ - .010) / .0555) ** 2.15) ** (1 / 2.15); tilt = Rl.T @ A([0, 0, 1.]); ax = np.cross([0, 0, 1.], tilt); an = min(math.asin(min(1., float(np.linalg.norm(ax)))), .16); put(i, 'sip', turn(ax, an) if an > 1e-3 else I3, CUP0 + A([0, 0, hz_]), A([rr, rr, 1.]) if lv > .02 else A([.001, .001, .001]))
        for S, s in SIDES:
            d1, d2, H, F_, sh, inn, SHOp, k_ = armout[S][i]; R0 = BONES['shoulder_' + S].R; Rsw = sh; put(i, 'shoulder_' + S, Rsw, inn); Ur = Rsw @ (R0.T @ BONES['upper_' + S].R); Ru = swing(Ur, d1); [put(i, b_ + S, Rsw.T @ swing(Ur, arc(Ur[:, 1], d1, w_)), Rsw.T @ (SHOp - inn)) for b_, w_ in rig.SWING]; put(i, 'upper_' + S, Rsw.T @ Ru, Rsw.T @ (SHOp - inn)); cb = float(np.linalg.norm(d1 + d2)) / 2; fat = 1 + .13 * (1 - cb); [(lambda q_, f_: put(i, b_ + S, Ru.T @ swing(Ru, q_[1]), Ru.T @ q_[0], A([f_, 1., f_])))(form.bent(np.zeros(3), d1, d2, UL * k_, FL * k_, t_, form.SOFT * k_), fat if t_ == .5 else 1 + (fat - 1) * .7) for b_, t_ in rig.BEND]; Rf = swing(Ru, d2); put(i, 'fore_' + S, Ru.T @ Rf, A([0, UL * k_, 0])); Hrel = Rf.T @ H @ (BONES['fore_' + S].R.T @ BONES['hand_' + S].R).T
            tw = 2 * math.atan2(*(lambda q_: (q_[1], q_[3]))(quat(Hrel))); tw = (tw + math.pi) % (2 * math.pi) - math.pi; put(i, 'twist_' + S, ry(tw * .62), A([0, FL * .55 * k_, 0])); put(i, 'hand_' + S, Rf.T @ H, A([0, FL * k_, 0])); Hn = Rf @ ry(tw * .85) @ (BONES['fore_' + S].R.T @ BONES['hand_' + S].R); put(i, 'wrist_' + S, Rf.T @ unquat(slerp(quat(Hn), quat(H), .5)), A([0, FL * k_, 0]))
            for fid in (1, 2, 4, 3): A1, B1 = finger_frames(S, s, fid, F_); put(i, f'f{fid}a_{S}', A1, _loc[f'f{fid}a_{S}'][1]); put(i, f'f{fid}b_{S}', B1, _loc[f'f{fid}b_{S}'][1])
        for S, s in SIDES:
            hip = tp[i] + Rp[i] @ ((_mir(form.HIP, s) - rig.PEL) * sc); low = tp[i] + Rp[i] @ ((_mir(form.ANK, s) - rig.PEL) * sc + A([0, 0, .050 * ch['tuck'][i]]) + A([0, -.015 * ch['tuck'][i], 0])); a = air[i]; ank = plant[S][i] * (1 - a) + low * a + A([0, 0, set_[i]]); far = ank - hip; reach_ = LEG_MAX * BONES['leg_' + S].len; far_ = float(np.linalg.norm(far)); rep['leg'] = max(rep['leg'], (far_ / BONES['leg_' + S].len if a < .01 else 0., i, S)); ank = ank if far_ < reach_ else hip + far * (reach_ / far_); fy = under[S][i] * (1 - a) + yaw[i] * a; lift = ch[S + 'p'][i]; Tn = rz(rad(form.FOOT_TURN) * s); roll_ = Tn @ rx(rad(lift)) @ Tn.T; Rfoot = Rr[i] @ rz(rad(fy)) @ roll_
            if abs(lift) > .1 and a < .5: piv = _mir(form.BALL - form.ANK, s) if lift > 0 else Tn @ A([0, .038, -form.ANK[2]]); ank = ank + Rr[i] @ rz(rad(fy)) @ (piv - roll_ @ piv)      # heel up: he rolls over the joint of the toes, which stay where they are; toes up: over the heel
            put(i, 'foot_' + S, M.T @ Rfoot, M.T @ (ank - root[i])); put(i, 'toes_' + S, Tn @ rx(-rad(ch[S + 'toe'][i] + max(0, lift) * (1 - a))) @ Tn.T, _loc['toes_' + S][1])
            d = ank - hip; L_ = float(np.linalg.norm(d)); R = swing(Rp[i] @ BONES['leg_' + S].R, d); k = L_ / BONES['leg_' + S].len; put(i, 'leg_' + S, Rp[i].T @ R, Rp[i].T @ (hip - tp[i]), A([1 / math.sqrt(max(k, .45)), k, 1 / math.sqrt(max(k, .45))]))
        put(i, 'bowl', Rb[i], tb[i]); level = Rb[i].T @ lean(-tilty[i] if False else tilty[i] * -1, tiltx[i], 0); put(i, 'broth', level, A([0, 0, form.BROTH]))
        for j in range(len(rig.FLOATS)): put(i, f'float_{j}', *fl[i][j])
    for b in out:                                                                                      # no jumps in sign
        Q = out[b][1]
        for i in range(1, N):
            if Q[i] @ Q[i - 1] < 0: Q[i] = -Q[i]
    return out, rep
class _E: pass
EYES_ = {'L': form.EYES[1], 'R': form.EYES[-1]}; EYE_IN = form.ER - form.EYE_OUT + form.RIM_H; SHUT = .34      # from the middle of the eye to the skin round it; how much of its depth is left when it is shut
def _breath(c): k = max(1, round(c.n / FPS * .30)); return k / (c.n / FPS)
def _win(N, loop): return np.ones(N) if loop else np.minimum(1, np.minimum(np.arange(N), np.arange(N)[::-1]) / 6.)
def _fade(N): x = np.arange(N)[::-1]; return np.clip(x / 9., 0, 1) ** 2 * (3 - 2 * np.clip(x / 9., 0, 1))
def _win2(i, dur): return max(0., min(1., i / 4., (dur - i) / 6.))
LIP0 = {b: BONES[b].p for b in rig.LOOP}; LIP_INV = np.linalg.inv(sum(np.roll(np.eye(8), o, 1) * w for o, w in ((-1, .125), (0, .75), (1, .125))))      # the points the curve must pass -> the points that pull it
def lip_place(f, T, U):
    """Place of a lip point: T along the line (-1 his right .. 1 his left), U +1 upper, -1 lower lip."""
    W = rig.MOUTH_W * f['w']; o = f['o']; r = f['r']; x = T * W * (1 - .22 * r); c = f['c']; line = -.45 * c + 1.45 * c * T * T + f['a'] * T * .5 + (f['a'] * .5 if T > .9 else 0); k = f['k']; line += k * (1. if T == 0 else -.85 if .4 < abs(T) < .9 else .1)
    rise = math.sqrt(max(0., 1 - T * T)) if abs(T) < 1 else 0.; rise = rise * (1 - .0 * r); y = line + (o * f['u'] * rise if U > 0 else -o * (1 - f['u']) * rise) + .0009 * U * rise; x = x * (1 + .10 * r * rise); x += f['s']
    dep = -(x * x) / .47 - (y * y) / 1.1 + f['p'] * (.55 + .45 * rise); return form.MOUTH + rig.MF @ A([x, -dep, y])
def _bean(c, N, chains, arms, Rc, tc, Rb, tb, slo):
    """Where the bean is, in the world: in the ladle it rolls, in a hand it lies, in the air it falls, in the soup it swims."""
    ev = sorted(c.beans, key=lambda e: e[0]); P = np.zeros((N, 3)); R = [None] * N; acc = np.zeros((N, 3)); cups = A([tc[i] + Rc[i] @ cup_of(chains[i][1])[0] for i in range(N)]); acc[1:-1] = (cups[2:] - 2 * cups[1:-1] + cups[:-2]) * FPS * FPS; roll = np.zeros(2); vel = np.zeros(2); turned = I3; rel = []
    if c.loop: acc[0] = acc[-1] = (cups[1] - 2 * cups[0] + cups[-2]) * FPS * FPS
    for i in [*range(N), *range(1, N)] if c.loop else range(N):                                          # a loop is run in once, so that it closes
        Rl = Rc[i] @ chains[i][1][-1][0]; g = Rl.T @ (A([0, 0, -G * 1.4]) - np.clip(acc[i], -30, 30) * .55); 
        for _ in range(4): dt = 1 / FPS / 4; k = 1 / .062; vel = vel + (g[:2] - roll * k * abs(min(g[2], -2.))) * dt * .9 - vel * 4.2 * dt; roll = roll + vel * dt
        m = np.linalg.norm(roll)
        if m > .036: roll = roll * .036 / m; vel *= .4
        rel.append(roll * (1. if c.loop else min(1, (N - 1 - i) / 10.)))
    if c.loop: rel = [r - rel[N - 1] for r in rel[N - 1:]]                                              # and begins where the other moves leave the bean
    def spot(i, where, k):
        if where == 'ladle': Rl = Rc[i] @ chains[i][1][-1][0]; tl = tc[i] + Rc[i] @ chains[i][1][-1][1]; x, y = rel[i]; h = .0 + (x * x + y * y) / (2 * .062) * .8; w = 1.; return tl + Rl @ (form.BEAN - form.TIP + A([x, y, h])), Rl @ ry(x / .036) @ rx(-y / .036)
        if where == 'hand':
            S = k.get('side', 'L'); s = 1 if S == 'L' else -1; d1, d2, H, F_, sh, inn, SHOp, k_ = arms[S][i]; W = SHOp + (d1 * UL + d2 * FL) * k_; o = k.get('o', (.042, 0, -.059)); Rh = Rc[i] @ H; ro = k.get('roll', 0.) * (i - k.get('f', i)); return tc[i] + Rc[i] @ W + Rh @ A([-s * o[1], o[0], o[2]]), Rh @ rx(ro)
        if where == 'soup': p = A(k['p'], float); return tb[i] + Rb[i] @ (A([p[0], p[1], form.BROTH + .006 + .004 * math.sin(i * .5)])), Rb[i] @ rz(i * .03) @ rx(.25 * math.sin(i * .4))
        if where == 'mouth': return tc[i] + Rc[i] @ (form.MOUTH + form.MOUTH_N * k.get('out', .0) - rig.CHE), Rc[i]
        p = A(k['p'], float); q = p + A(k.get('v', (0, 0, 0)), float) * (i - k.get('f', i)); return q, rx(0) if 'v' not in k else turn(np.cross([0, 0, 1.], A(k['v']) + 1e-9), np.linalg.norm(A(k['v'])) * (i - k.get('f', i)) / .036)
    for i in range(N):
        j = max(a for a, e in enumerate(ev) if e[0] <= i); f, where, k = ev[j]; k = {**k, 'f': f}
        if where == 'fly':
            f1 = ev[j + 1][0]; a, Ra = spot(f, *(lambda e: (e[1], {**e[2], 'f': e[0]}))(ev[j - 1])); b, _ = spot(min(f1, N - 1), ev[j + 1][1], {**ev[j + 1][2], 'f': f1}); T = (f1 - f) / FPS; s = (i - f) / FPS; P[i] = a + (b - a) * (s / T); P[i][2] += .5 * G * s * (T - s); R[i] = turn(k.get('axis', (1, .3, 0)), s * k.get('spin', 9.)) @ Ra
        else: P[i], R[i] = spot(i, where, k)
    # turning settles where the kinds meet
    for a in range(1, len(ev)):
        f = ev[a][0]
        if f >= N or ev[a][1] == 'fly': continue
        q0 = quat(R[f - 1])
        for i in range(f, min(f + 6, N)): R[i] = unquat(slerp(q0, quat(R[i]), (i - f + 1) / 7))
    return R, P
PINCH = (.064, .007, -.036)
PIECE = dict(tofu=(.038, .0295, .0135, .049), leek=(.033, .006, .010, .044), wakame=(.056, .014, .018, .058))      # how wide a piece is from its middle, how deep and how high it goes at the broth, how far its middle stays from the wall
def _floats(c, N, slo, tc, tb, Rb, Rc, SC, t, lad, held, limbs, lips, bean):
    """What swims in the broth. First it swims from frame to frame: belly, arms, ladle, bean, the other pieces and the wall push, and each piece wants to go home. That says on which side of things it passes.
    Then the whole way is drawn smooth and pushed clear again, in turns, until it is both. So a piece begins to move before something arrives, as if the water pushed it."""
    F = rig.FLOATS; n = len(F); H = A([[r * math.sin(rad(a)), -r * math.cos(rad(a))] for _, a, r, _ in F]); WIDE, LOW, TOP, EDGE = A([PIECE[k] for k, *_ in F]).T; lim = form.wall(form.BROTH) - EDGE; leaf = A([k == 'wakame' for k, *_ in F]); al = np.arange(N); EYE = np.eye(n, dtype=bool)
    L = A(limbs); Mb = np.einsum('nji,njk->nik', Rb, Rc) / SC[:, None]; vb = np.einsum('nj,njk->nk', tb - tc, Rc) / SC + rig.CHE; way_ = np.einsum('nji,nj->ni', Rb, tc - tb)[:, :2]; home = H[None] - slo[:, None, :2] * 1.1      # all in the axes of the bowl
    O, Rl = A([o for o, _ in lad]), A([r for _, r in lad]); Q = np.einsum('nji,nqj->nqi', Rb, np.einsum('nij,qj->nqi', Rl, CUPS) + (O - tb)[:, None]); cup = np.einsum('nji,nj->ni', Rb, O + Rl @ CUP0 - tb); wetp = (Q[:, :, 2] > form.BROTH - .036) & (Q[:, :, 2] < form.BROTH + .022); dip = sstep(form.BROTH + .120, form.BROTH + .045, cup[:, 2])
    B_ = np.einsum('nji,nj->ni', Rb, bean - tb); bean_r = .049 * np.sqrt(np.maximum(1 - (np.maximum(np.abs(B_[:, 2] - form.BROTH + .008) - .021, 0) / .038) ** 2, 0)); gone = np.zeros((N, n), bool)
    for f0, j, where, t_, k in c.foods: gone[f0 if where == 'ladle' else f0 + 1:, j] = where not in ('back', 'new')      # taken out: it is in nobody's way
    slim = np.where(leaf, .044, WIDE + .005); spots = [(j, w) for j in range(n) for w in ((-1, 0, 1) if leaf[j] else (0,))]; sj, sw = np.array([s[0] for s in spots]), A([s[1] * .052 for s in spots]); first = [np.where(sj == j)[0] for j in range(n)]
    def belly(P, I, out_=True):
        """How far each piece has to go to be clear of his belly, as it really stands at the height of the broth, and which way is out. The long leaf turns its side to him, and both its ends count as well."""
        k = len(I); al_ = np.stack([-P[..., 1], P[..., 0]], -1) / np.maximum(np.linalg.norm(P, axis=-1), 1e-6)[..., None]; Y = P[:, sj] + al_[:, sj] * sw[None, :, None]; Y = np.stack([Y, Y + A([1e-3, 0]), Y + A([0, 1e-3])], 1) if out_ else Y[:, None]; Y = np.concatenate([Y, np.full(Y.shape[:-1] + (1,), form.BROTH)], -1).reshape(k, -1, 3)
        d = form.bulb((np.einsum('nqi,nij->nqj', Y, Mb[I]) + vb[I][:, None]).reshape(-1, 3)).reshape(k, 3 if out_ else 1, -1); near = np.stack([d[:, 0][:, f].argmin(1) + f[0] for f in first], 1); r = np.arange(k)[:, None]; need = np.maximum(slim - d[:, 0][r, near], 0)
        if not out_: return need
        g = np.stack([d[:, 1] - d[:, 0], d[:, 2] - d[:, 0]], -1); g = g / np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-9); return need, g[r, near]
    def arms(P, I):
        b = L[I]; z = b[:, :, None, 2] - form.BROTH; off = np.maximum(np.maximum(z - TOP, -z - LOW), 0); r2 = b[:, :, None, 3] ** 2 - off ** 2; d = P[:, None] - b[:, :, None, :2]; m = np.maximum(np.linalg.norm(d, axis=-1), 1e-6); return np.where((r2 > 0) & ~leaf, np.sqrt(np.maximum(r2, 0)) + WIDE - m, -9), d / m[..., None]          # the leaf slides below them
    def ladle(P, I):
        """The cup and its neck, whatever of them is in the broth: always out from the middle of the cup."""
        d = P - cup[I][:, None, :2]; m = np.maximum(np.linalg.norm(d, axis=-1), 1e-6); u = d / m[..., None]; q = Q[I][:, :, None, :2] - cup[I][:, None, None, :2]; along = (q * u[:, None]).sum(-1); side = np.abs(q[..., 0] * u[:, None, :, 1] - q[..., 1] * u[:, None, :, 0]); w = WIDE + .006; s = np.where(wetp[I][:, :, None] & (side < w), along + np.sqrt(np.maximum(w ** 2 - side ** 2, 0)), -9).max(1); return np.maximum(np.where(s > 0, s - m, 0), 0) * ~gone[I], u
    def long(P, I, j):
        """The long leaf against the other pieces, with its middle and both ends: how far it would have to go, and where to."""
        a = np.stack([-P[:, j, 1], P[:, j, 0]], -1) / np.maximum(np.linalg.norm(P[:, j], axis=-1), 1e-6)[:, None]; d = (P[:, j, None] + a[:, None] * A([-.050, 0, .050])[None, :, None])[:, :, None] - P[:, None, ~leaf]; m = np.maximum(np.linalg.norm(d, axis=-1), 1e-6); o = np.where(gone[I][:, None, ~leaf], -9, WIDE[~leaf] + .038 - m).reshape(len(P), -1); k = o.argmax(1); r = np.arange(len(P)); return o[r, k], (d / m[..., None]).reshape(len(P), -1, 2)[r, k], np.where(~leaf)[0][k % (~leaf).sum()]
    def push(P, I, tight):
        """Once round: everything that pushes, the wall last. tight: how much each piece was held between him and the wall before; then an arm is no obstacle, the piece slips out under it."""
        r = np.arange(len(I))[:, None]; o, u = arms(P, I); k = o.argmax(1); j = np.arange(n); P = P + (u[r, k, j] * (np.maximum(o[r, k, j], 0) * (1 - np.minimum(1, tight * 40)))[..., None])
        if wetp[I].any(): o, u = ladle(P, I); P = P + u * o[..., None]
        d = P - B_[I][:, None, :2]; m = np.maximum(np.linalg.norm(d, axis=-1), 1e-6); P = P + d / m[..., None] * (np.maximum(bean_r[I][:, None] + WIDE + .003 - m, 0) * (bean_r[I][:, None] > 0) * ~gone[I])[..., None]
        d = P[:, :, None] - P[:, None]; m = np.maximum(np.linalg.norm(d, axis=-1), 1e-6); no = EYE | leaf[:, None] | leaf[None] | gone[I][:, :, None] | gone[I][:, None]; o = np.where(no, 0, np.maximum(WIDE[:, None] + WIDE[None] + .002 - m, 0)); P = P + (d / m[..., None] * o[..., None]).sum(2) * .5
        for j in np.where(leaf)[0]: o, u, q = long(P, I, j); o = np.maximum(o, 0)[:, None] * u; P[:, j] += o * .6; P[r[:, 0], q] -= o * .4
        o, u = belly(P, I); P = P + u * o[..., None]; m = np.linalg.norm(P, axis=-1); P = P * np.minimum(1, lim / np.maximum(m, 1e-6))[..., None]; tight = belly(P, I, False); s = np.sign(way_[I][:, None, 0] * P[..., 1] - way_[I][:, None, 1] * P[..., 0]); s = np.where(s == 0, 1, s)
        return P + np.stack([-P[..., 1], P[..., 0]], -1) / np.maximum(np.linalg.norm(P, axis=-1), 1e-6)[..., None] * (s * np.minimum(tight, .03) * .6)[..., None], tight      # no room left between him and the wall: it slips aside, along the wall
    def still(i):
        """Where everything comes to rest when nothing moves."""
        P, q = H[None].copy(), np.zeros((1, n))
        for _ in range(60): P, q = push(P, np.array([i]), q)
        return P[0]
    rest0 = still(0); rest1 = rest0 if c.loop else still(N - 1); p, v, h = rest0.copy(), np.zeros((n, 2)), np.zeros((1, n)); X = np.zeros((N, n, 2)); held_ = np.zeros((N, n))
    for i in range(N):
        for f0, j, vv in c.kicks:
            if f0 == i: v[j] = v[j] + vv
        for _ in range(3):
            v = v + ((home[i] - p) * 26 - v * 6.5) / FPS / 3; p = p + v / FPS / 3; d = p - cup[i, :2]; m = np.maximum(np.linalg.norm(d, axis=1), 1e-6); o = np.maximum(.094 + WIDE - m, 0) * dip[i] * ~gone[i]; q, h = push((p + d / m[:, None] * o[:, None])[None], al[i:i + 1], h); v = v + (q[0] - p) * 6; p = q[0]
        X[i] = p; held_[i] = h
    f = sstep(max(N * .6, N - 34), N - 1, al)[:, None, None]; X = X * (1 - f) + rest1 * f; X[0] = rest0
    for it in range(90):
        Y = X.copy(); Y[1:-1] = X[1:-1] + (X[:-2] - 2 * X[1:-1] + X[2:]) * .25 + (home[1:-1] - X[1:-1]) * .015; X, held_ = push(Y, al, held_); D = X - Y; X[1:-1] += (D[:-2] + D[2:]) * (.35 if it < 80 else 0); X[0], X[-1] = rest0, rest1
        for k, w in ((1, .9), (2, .75), (3, .5)): held_[k:] = np.maximum(held_[k:], held_[:-k] * w); held_[:-k] = np.maximum(held_[:-k], held_[k:] * w)      # what is held stays held for a moment
    for k in range(5):                                                                                  # the last trembling goes; the leaf, which slides below things, is drawn softer still
        Y = np.pad(X, ((2, 2), (0, 0), (0, 0)), 'edge'); Y = (Y[:-4] + 4 * Y[1:-3] + 6 * Y[2:-2] + 4 * Y[3:-1] + Y[4:]) / 16; Y[0], Y[-1] = rest0, rest1; X = np.where((k == 0) | leaf[None, :, None], Y, X)
    def sink(P, I):
        """Where no way is left beside an arm it goes under it; and the leaf goes under the others: how deep."""
        b = L[I]; o, _ = arms(P, I); m = np.maximum(np.linalg.norm(P[:, None] - b[:, :, None, :2], axis=-1) - np.where(leaf, .074, WIDE), 0); r2 = b[:, :, None, 3] ** 2 - m ** 2; D = (np.where(r2 > 0, form.BROTH + TOP + .002 - b[:, :, None, 2] + np.sqrt(np.maximum(r2, 0)), 0).clip(0, .075) * sstep(.003, .012, np.where(leaf, b[:, :, None, 3] - m, o))).max(1)
        for j in np.where(leaf)[0]: D[:, j] = np.maximum(D[:, j], ((LOW + .018 + D) * ~gone[I] * ~leaf * sstep(WIDE + .075, WIDE + .055, np.linalg.norm(P[:, j, None] - P, axis=-1))).max(1) * sstep(.004, .016, long(P, I, j)[0]))
        return D
    D = sink(X, al); D_ = np.pad(D, ((9, 9), (0, 0)), 'wrap' if c.loop else 'edge'); D_ = np.max([D_[k:k + N + 10] for k in range(9)], axis=0); D_ = np.mean([D_[k + 1:k + 1 + N] for k in range(9)], axis=0)      # it goes down before the arm is there and comes up after it, without a jerk
    if not c.loop: a, b = (1 - sstep(0, 9, al))[:, None], sstep(N - 10, N - 1, al)[:, None]; D_ = D_ * (1 - a) * (1 - b) + sink(rest0[None], al[:1]) * a + sink(rest1[None], al[-1:]) * b
    w0 = _win(N, c.loop); sw_ = lambda i, k, ph, g=math.sin: g(2 * math.pi * t[i] * _slow(c, k) + ph) - g(2 * math.pi * t[0] * _slow(c, k) + ph); out = []
    for i in range(N):
        row = []; w = w0[i]
        for j, (kind, *_x) in enumerate(F):
            ph = j * 1.7; q = X[i, j] + w * .0020 * A([sw_(i, 1, ph), sw_(i, 1, ph, math.cos)]); z = -(slo[i, 0] * q[0] + slo[i, 1] * q[1]) * 1.66 + w * .0016 * sw_(i, 2, ph * 2); spin = (X[i, j] - H[j]) @ A([1., .6]) * 9 if kind != 'wakame' else math.atan2(H[j, 0] * X[i, j, 1] - H[j, 1] * X[i, j, 0], H[j] @ X[i, j])      # the long leaf keeps along the wall
            T, R = A([q[0], q[1], form.BROTH + z - D_[i, j]]), rz(rad(slo[i, 0] * (160 if kind != 'wakame' else 30) + 3 * w * sw_(i, 1, ph)) + spin) @ rx(.05 * w * sw_(i, 2, ph))
            base, size = (T, R), 1.                                                                      # a piece can be taken out: into the ladle, between two fingers, into the mouth; 'back' lets it swim again, 'new' lets another one rise from below
            for f0, jj, where, t_, k in c.foods:
                if jj != j or i < f0: continue
                u = ease((i - f0) / t_, k.get('kind', 'io'))
                if where == 'ladle': o, Rl_ = lad[i]; g, Rg = o + Rl_ @ (CUP0 + A(k.get('o', (-.002, -.008, -.011)))), Rl_ @ rz(k.get('turn', .4))
                elif where in ('hand_L', 'hand_R'): g, Rg = held(i, where[-1], k.get('o', PINCH)); Rg = Rg @ rx(k.get('turn', .9))
                elif where == 'mouth': g, Rg = lips(i); g = g + Rg @ form.MOUTH_N * 4 * k.get('out', .0) * (1 - u)      # out: it comes to the mouth from the front
                else: g = None
                goal = base if g is None else (Rb[i].T @ (g - tb[i]), Rb[i].T @ Rg)
                if where == 'back' and i > f0 + t_: s_ = i - f0 - t_; goal = (base[0] - A([0, 0, .070 * math.exp(-s_ / 5.5) * math.sin(s_ * .45) * (1 - sstep(16, 26, s_))]), base[1])      # it falls in, goes under for a moment and comes up again
                if where == 'new': T, R, size = base[0] - A([0, 0, .055 * (1 - u)]), base[1], 1. if u > 0 else 0.; continue
                x = min(1., (i - f0) / t_); u_ = A([u, u, u]) if where not in ('ladle', 'back') else A([1, 1, 0]) * ease(max(0., x - .3) / .7, 'io') + A([0, 0, 1]) * u if where == 'ladle' else A([1, 1, 0]) * ease(min(1., x / .6), 'io') + A([0, 0, 1]) * max(0., (x - .35) / .65) ** 2      # up and then in; out over the lip and then down
                T, R = T * (1 - u_) + goal[0] * u_ + A([0, 0, 4 * k.get('arc', 0.) * u * (1 - u)]), unquat(slerp(quat(R), quat(goal[1]), u)); size = 1. - .97 * sstep(k.get('small', .8), 1., u) if where == 'mouth' else size
            row.append((R, T, np.full(3, size)))
        out.append(row)
    return out
def _slow(c, k): return max(k, round(c.n / FPS * .22 * k)) / (c.n / FPS)
# ------------------------------------------------------------------ bones in the world, for tests and pictures
def worlds(out, i):
    W = {}
    for b in NAMES:
        T, Q, S = (out[b][k][i] for k in range(3)); L = np.eye(4); L[:3, :3] = unquat(Q) * S; L[:3, 3] = T; W[b] = L if BONES[b].parent is None else W[BONES[b].parent] @ L
    return W
