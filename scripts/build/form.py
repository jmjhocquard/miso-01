"""MISO v4, the form. Signed distances only, no mesh: the sketches, the cage, the unwrap and the collision tests all ask this file.
Units: 1 = 18.1 cm. He stands on z = 0 and looks along -y. His left hand is on +x, and so is the ladle.
He is one creature: a garlic bulb on two short root feet, with a stalk that has bent over and hardened into a ladle.
In the bath he stands on the floor of the bowl (BATH), out of it on the table."""
import math
import numpy as np
from fields import smin, smax, sellip, catmull, sstep, sphere, rot
A = np.array; TAU = 2 * math.pi
unit = lambda v: v / np.linalg.norm(v, axis=-1, keepdims=True)

# ------------------------------------------------------------------ bulb and stalk
UP = .022                                                    # how far the legs lift the bulb
LINE = [(0, 0, .050), (0, 0, .25), (-.0010, 0, .36), (-.0050, .001, .45), (-.0130, .003, .53), (-.0205, .004, .600), (-.0200, .004, .665), (-.0050, .001, .730),
        (.031, -.007, .786), (.086, -.017, .816), (.145, -.027, .806), (.190, -.036, .766), (.212, -.043, .710), (.216, -.046, .650)]
PROF = [(.0520, 0), (.0522, .035), (.0545, .070), (.0610, .1040), (.0740, .1350), (.0980, .1690), (.135, .2000), (.185, .2270), (.240, .2430), (.300, .2480), (.355, .2410), (.405, .2210), (.450, .1880),
        (.492, .1470), (.532, .1080), (.572, .0790), (.612, .0610), (.660, .0480), (.72, .0400), (.80, .0352), (.89, .0318), (.98, .0292), (1.06, .0272), (1.15, .0262)]
LINE = [(x, y, z + UP) for x, y, z in LINE]; PROF = [(s + UP, r) for s, r in PROF]
_c = catmull([(*p, 0) for p in LINE], 40)[:, :3]
_l = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_c, axis=0), axis=1))] + LINE[0][2]        # length along the axis; equals the height while the axis is straight
SEND = float(_l[-1])
PROF = [p for p in PROF if p[0] < SEND - .10] + [(SEND - .090, .0275), (SEND - .062, .0282), (SEND - .040, .0335), (SEND - .022, .0350), (SEND - .008, .0318), (SEND, .0262)]      # the knuckle: here the stalk has hardened into the ladle
def _frames():
    T = unit(np.gradient(_c, axis=0)); X = np.zeros_like(T); X[0] = (1, 0, 0)
    for i in range(1, len(T)):
        x = X[i - 1] - T[i] * (X[i - 1] @ T[i]); X[i] = x / np.linalg.norm(x)
    return T, X, np.cross(X, T)
_T, _X, _F = _frames(); _w = sstep(.54, .72, _l)[:, None]
_X = unit(_X * _w + A([1., 0, 0]) * (1 - _w)); _F = unit(_F * _w + A([0, -1., 0]) * (1 - _w))     # rings of the bulb stay level and tip only in the neck
at = lambda arr, s: np.stack([np.interp(s, _l, arr[:, k]) for k in range(3)], -1)
_p = catmull([(a, b, 0, 0) for a, b in PROF], 30)[:, :2]; _p[:, 1] = np.maximum(_p[:, 1], 0)
_u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_p, axis=0), axis=1))]; UEND = float(_u[-1])
prof = lambda u: (np.interp(u, _u, _p[:, 0]), np.interp(u, _u, _p[:, 1]))
radius = lambda s: np.interp(s, _p[:, 0], _p[:, 1])
CLOVES = (104, 142, 180, -142, -104)                           # soft furrows between the cloves: none on the face
def cloves(a, s):
    a = a - 13 * sstep(.55, .78, s); g = sum(np.exp(-np.abs(((a - c + 180) % 360 - 180) / 11.0) ** 1.6) for c in CLOVES)
    return g * (.060 * sstep(.36, .50, s) * (1 - sstep(.57, .74, s)) + .016 * sstep(.20, .34, s) * (1 - sstep(.45, .60, s)) + .034 * (1 - sstep(.10, .26, s)))
DEPTH = lambda s: .93 + .07 * sstep(.50, .74, s)             # a little flatter from front to back
def surf0(a, u):
    """The plain bulb, without the relief of the face: point at the bearing a (degrees, 0 = front, + = his left) and the length u along the outline."""
    s, r = prof(u); r = r * (1 - cloves(a, s)); t = np.radians(a)
    return at(_c, s) + r[..., None] * (np.sin(t)[..., None] * unit(at(_X, s)) + (np.cos(t) * DEPTH(s))[..., None] * unit(at(_F, s)))
def normal0(a, u, e=1e-3): return unit(np.cross(surf0(a + e * 60, u) - surf0(a - e * 60, u), surf0(a, u + e) - surf0(a, u - e)))
def surf(a, u):
    """Point of the skin of the bulb: the plain form and on it the soft relief of the face."""
    p = surf0(a, u); d = relief(p); return p if not np.any(d) else p + normal0(a, u) * d[..., None]
def normal(a, u, e=1e-3): return unit(np.cross(surf(a + e * 60, u) - surf(a - e * 60, u), surf(a, u + e) - surf(a, u - e)))
relief = lambda P: np.zeros(np.shape(P)[:-1])                 # defined with the face below
_top = int(np.argmax(_p[:, 1])); u_at = lambda z: float(np.interp(z, _p[:, 0], _u))      # outline length at a height
def bulb(P):
    """Bulb without the stalk loop."""
    z = np.clip(P[:, 2], LINE[0][2], .74); cx, cy = np.interp(z, _l, _c[:, 0]), np.interp(z, _l, _c[:, 1]); x, y = P[:, 0] - cx, (P[:, 1] - cy) / DEPTH(z)
    q = np.hypot(x, y); r = radius(z) * (1 - cloves(np.degrees(np.arctan2(x, -y)), z)); g = np.gradient(_p[:, 1], _p[:, 0] + np.arange(len(_p)) * 1e-9); sl = np.clip(np.interp(z, _p[:, 0], g), -3, 3)
    side = (q - r) / np.sqrt(1 + sl * sl); low = PROF[0][0] - P[:, 2]
    # the underside is flat: near it the distance is taken to the outline itself
    k = _p[::12]; near = P[:, 2] < PROF[0][0] + .06
    if near.any():
        w = np.stack([P[near, 2], q[near]], 1); a, b = k[:-1][:60], np.diff(k, axis=0)[:60]; t = np.clip(((w[:, None] - a) * b).sum(2) / np.maximum((b * b).sum(1), 1e-12), 0, 1); d = np.linalg.norm(w[:, None] - a - b * t[..., None], axis=2).min(1); side[near] = np.where((side[near] < 0) & (low[near] < 0), -d, d)
    side = side - relief(P); return np.where(P[:, 2] > NECK, np.maximum(side, P[:, 2] - NECK), side)
NECK = .66
def stalk(P):
    from fields import tube
    i = np.linspace(int(np.searchsorted(_l, .58)), len(_l) - 1, 28).astype(int)
    return tube(P, [(*_c[j], float(radius(_l[j]))) for j in i], 8)

# ------------------------------------------------------------------ face
EYE_A, EYE_Z = 22.0, .369 + UP; ER = .0575; EYE_SQ = A([.88, 1.0, 1.10]); EYE_OUT = .0245   # the ball stands .019 proud of the skin, higher than wide
MOUTH_Z = .307 + UP; MOUTH_W = .034
EYE_RIM, RIM_H = .0480, .0075                                 # the skin rises in a soft rim that hugs the shells of the lids: radius (before the squash of the eye) and height
class Eye:
    """Place and axes of one eye: x to the side, y up, n forward. The gaze starts parallel to the axis of the body, not along the skin."""
    def __init__(e, sd):
        a = A(EYE_A * sd); u = A(u_at(EYE_Z)); e.sd, e.a, e.u = sd, float(a), float(u); e.p = surf0(a, u); e.n = normal0(a, u)
        n = unit(e.n * A([1, 1, .35])); e.n = n; e.x = unit(np.cross([0, 0, 1.], n)); e.y = np.cross(n, e.x); e.c = e.p - n * (ER - EYE_OUT); e.M = np.stack([e.x, -e.n, e.y], 1)     # local axes as columns: side, back, up
    def local(e, P): return (P - e.c) @ e.M
EYES = {1: Eye(1), -1: Eye(-1)}
def eyeball(P, e, grow=0.): q = e.local(P); return sellip(q, (0, 0, 0), EYE_SQ * (ER + grow))
def eye_radius(P):
    """How far a point lies from the line of sight of the nearer eye, measured in the squashed circle of the eye. Large behind the head."""
    P = np.asarray(P, float); q = (P * A([1., 1, 1]) if P.ndim == 1 else P).reshape(-1, 3).copy(); q[:, 0] = np.abs(q[:, 0]); l = EYES[1].local(q); r = np.hypot(l[:, 0] / EYE_SQ[0], l[:, 2] / EYE_SQ[2]); return np.where(np.abs(l[:, 1]) < .075, r, 9.).reshape(P.shape[:-1])
CHEEK = surf0(A(41.), A(u_at(MOUTH_Z + .008)))
def relief(P):
    """Height of the face over the plain bulb: rims round the eyes, two cheeks, a little muzzle, a dip at the corners of the mouth."""
    P = np.asarray(P, float); q = P.reshape(-1, 3); out = np.zeros(len(q)); on = (q[:, 1] < -.02) & (q[:, 2] > .20) & (q[:, 2] < .56)
    if on.any():
        x = q[on] * A([1., 1, 1]); x[:, 0] = np.abs(x[:, 0]); r = eye_radius(x); g = lambda c, *s: np.exp(-(((x - A(c)) / A(s)) ** 2).sum(1)); rim = RIM_H * np.exp(-(np.maximum(r - EYE_RIM, 0) / .0135) ** 2); z = MOUTH_Z
        d = rim + (.0085 * g(CHEEK, .050, .070, .036) + .0045 * g((0, -.24, z - .004), .040, .09, .030) - .0030 * g((MOUTH_W * 1.22, -.24, z + .002), .0105, .09, .0135)) * (1 - np.exp(-(np.minimum(r - EYE_RIM - .001, 0) / .02) ** 2) * (r < EYE_RIM)); out[on] = d
    return out.reshape(P.shape[:-1])
MOUTH_U = u_at(MOUTH_Z); MOUTH = surf(A(0.), A(MOUTH_U)); MOUTH_N = normal(A(0.), A(MOUTH_U))

# ------------------------------------------------------------------ arms: they leave the bulb like roots, thick and round, and get slimmer towards the hand. Modelled half-way between hanging and reaching
N, DU = 64, .0245; col = lambda c: c * 360 / N; row = lambda j: MOUTH_U + j * DU          # the grid of the mesh: 64 columns, row 0 through the mouth
SH_COL, SH_ROW = 11, 0; ARM_A = col(SH_COL)
SHO = surf0(A(ARM_A), A(row(SH_ROW))) * A([.935, .935, 1]); UL, FL = .100, .090; SOFT = .054          # the elbow is no hinge: the arm bends over this length before and after it
_d1, _d2 = unit(A([.76, -.44, -.48])), unit(A([.52, -.62, -.58]))
ELB = SHO + _d1 * UL; WRI = ELB + _d2 * FL
HX = unit(A([.50, -.60, -.62])); HZ = unit(A([.80, .10, .55]) - HX * (HX @ A([.80, .10, .55]))); FWD = -np.cross(HX, HZ) * -1; FWD = unit(FWD) if FWD[1] < 0 else -unit(FWD)
HAND = np.stack([HX, FWD, HZ], 1)                            # to the finger tips, to the thumb, back of the hand
ARM_R = ([0, .030, .060, .100, .135, .170, .190, .215], [.0500, .0475, .0425, .0375, .0350, .0318, .0300, .0295])
def bent(S, a, b, ul, fl, t, r=SOFT):
    """Point and direction of an arm that bends softly: t in 0..1 runs through the elbow, from r before it to r after it. S: shoulder; a, b: directions of upper arm and forearm."""
    r1, r2 = min(r, ul * .8), min(r, fl * .8); E = S + a * ul; P0, P2 = E - a * r1, E + b * r2; return (1 - t) ** 2 * P0 + 2 * t * (1 - t) * E + t * t * P2, unit((1 - t) * (E - P0) + t * (P2 - E))
def chain(P, K, R):
    a, b = K[:-1], np.diff(K, axis=0); w = P[:, None] - a[None]; t = np.clip((w * b).sum(2) / (b * b).sum(1), 0, 1); d = np.sqrt(((w - b * t[..., None]) ** 2).sum(2)) - (R[:-1] + np.diff(R) * t); i = d.argmin(1); k = np.arange(len(P)); return d[k, i], i + t[k, i]
def _axis():
    """The resting arm: places on it, measured along the straight bones, so that .100 is the elbow and .190 the wrist whatever the bend cuts off."""
    s, P = [], []
    for x in np.linspace(0, UL - SOFT, 60): s.append(x); P.append(SHO + _d1 * x)
    for t in np.linspace(0, 1, 121)[1:]: s.append(UL - SOFT + 2 * SOFT * t); P.append(bent(SHO, _d1, _d2, UL, FL, t)[0])
    for x in np.linspace(SOFT, FL, 60)[1:]: s.append(UL + x); P.append(ELB + _d2 * x)
    for x in np.linspace(0, .05, 40)[1:]: s.append(UL + FL + x); P.append(WRI + unit(_d2 * (1 - x / .05) + HX * (x / .05)) * x)
    return A(s), A(P)
AX_S, AX_P = _axis(); AX_T = unit(np.gradient(AX_P, axis=0))
def arm_point(s):
    g = lambda M: A([np.interp(s, AX_S, M[:, k]) for k in range(3)]); return g(AX_P), unit(g(AX_T)), float(np.interp(s, *ARM_R))
_AS = AX_S[AX_S < UL + FL + .014][::7]; _AK = A([arm_point(x)[0] for x in _AS]); _AR = np.interp(_AS, *ARM_R)
def near_arm(P): d, k = chain(P, _AK, _AR); return d, np.interp(k, np.arange(len(_AS)), _AS)
# hand in its own axes (x to the tips, y to the thumb, z back of the hand): a full palm, three short fingers like cloves, a thumb that can meet them
FINGERS = {1: ((.046, .0235), (.0775, .0385), .0172), 2: ((.052, -.0005), (.0865, -.0005), .0176), 4: ((.046, -.0245), (.0735, -.0395), .0164)}      # 3 is the thumb
THUMB = ((.008, .014, -.004, .0180), (.0225, .0390, -.0070, .0178), (.0350, .0565, -.0098, .0160))
def rod(q, pts): c = catmull([list(p) for p in pts], 7); return chain(q, c[:, :3], c[:, 3])[0]
def hand(q):
    d = smin(sellip(q, (.034, -.0005, .0005), (.0365, .0385, .0255), 2.2), sellip(q, (.012, 0, 0), (.030, .030, .0250)), .020)
    for (x0, y0), (x1, y1), r in FINGERS.values(): d = smin(d, rod(q, [(x0, y0, .0010, r), ((x0 + x1) / 2, (y0 + y1) / 2, .0025, r), (x1, y1, -.0005, r * .92)]), .0080)
    d = smin(d, rod(q, THUMB), .018)
    return smax(d, -sellip(q, (.040, -.003, -.0385), (.026, .022, .0125)), .014)
FILLET = lambda s: .010 + .042 * (1 - sstep(.035, .105, s))                # widest where the arm leaves the bulb, gone at the elbow: shoulder and bulb are one thing
def with_arm(b, P):
    d, s = near_arm(P); b = smin(b, d, FILLET(s)); q = (P - WRI) @ HAND; on = q[:, 0] > -.045
    if on.any(): b[on] = smin(b[on], hand(q[on]), .014)
    return b

# ------------------------------------------------------------------ legs: two short roots that flow out of the underside, each ending in a soft foot with three toes
HIP = A([.091, .000, .122]); ANK = A([.100, .004, .050]); BALL = A([.1110, -.073, .022]); FOOT_TURN = 13.; HIP_R, ANK_R = .0590, .0455; FOOT_C = A([.100, -.025, 0]); HIPK = .050
TOES = ((-.0305, -.0580, .0225), (.0020, -.0685, .0243), (.0340, -.0560, .0215))              # place in the axes of the foot, radius
def leg(P):
    """His left leg with the foot, standing."""
    d = rod(P, [(*HIP, HIP_R), (*(HIP + ANK) / 2, (HIP_R + ANK_R) / 2), (*ANK, ANK_R)]); q = (P - FOOT_C) @ rot('Z', FOOT_TURN)
    f = sellip(q, (0, 0, .0230), (.0545, .0730, .0240), 2.3); f = smin(f, sellip(q, (0, .0154, .0365), (.0455, .0480, .0320)), .03)
    for x, y, r in TOES: f = smin(f, sellip(q, (x, y, r * .98), (r, r * 1.22, r)), .010)
    return smax(smin(d, f, .03), -P[:, 2] + .0004, .008)
def seat(rise, fwd):
    """Where the shoulder joint sits: it slides under the skin of the bulb, up and down by `rise`, `fwd` degrees to the front. This is what lets short arms reach over his head and meet before his belly."""
    b = math.radians(ARM_A - fwd); z = SHO[2] + rise; q = float(np.interp(z, _p[:, 0], _p[:, 1])) * .935; return A([math.sin(b) * q, -math.cos(b) * q * .93, z])
def left_form(P):
    """Bulb, arm, hand, leg and foot of his left side as one form."""
    return with_arm(smin(bulb(P), leg(P), HIPK), P)
def skin(P):
    M = P * A([-1, 1, 1]); r = P[:, 0] < 0; Q = np.where(r[:, None], M, P); b = bulb(P); b = smin(b, leg(Q), HIPK); return smin(with_arm(b, Q), stalk(P), .010)

# ------------------------------------------------------------------ bowl: a full belly on a high foot, a lip that opens a little
RIM, FLOOR, BROTH = .345, .092, .280; BATH = FLOOR                                                         # he stands on the floor of the bowl
_foot = [(.060, .0520), (.085, .0515), (.108, .0490), (.1175, .0420), (.1200, .0300), (.1215, .0140), (.1255, .0035), (.1330, .0), (.1420, .0), (.1500, .0030), (.1545, .0120), (.1560, .0260), (.1580, .0420)]
_out = [tuple(p[:2]) for p in catmull([(a, b, 0, 0) for a, b in ((.1560, .0260), (.1580, .0420), (.1760, .0535), (.2150, .0660), (.2620, .0920), (.3030, .1300), (.3340, .1800), (.3530, .2330), (.3640, .2820), (.3725, .3220), (.3765, .3360))], 3)][4:]
_lip = [(.3775, .3410), (.3750, .3448), (.3700, .3462), (.3645, .3448), (.3610, .3408)]
_in = [tuple(p[:2]) for p in catmull([(a, b, 0, 0) for a, b in ((.3610, .3408), (.3570, .3230), (.3490, .2830), (.3380, .2350), (.3180, .1870), (.2870, .1450), (.2450, .1160), (.1980, .1000), (.1450, .0935), (.0900, .0920))], 3)][1:]
SEC = [(0, .0520), (.030, .0520)] + _foot + _out + _lip + _in + [(.045, .0920), (0, .0920)]                # section from the middle of the underside round to the middle of the floor
_ip = A(SEC[SEC.index(_lip[-1]):]); wall = lambda z: float(np.interp(z, _ip[::-1, 1], _ip[::-1, 0]))      # radius of the inner wall at a height
RIM_R = .3700
_sa, _sb = A(SEC)[:-1], np.diff(A(SEC), axis=0); _sl, _sy = np.maximum((_sb * _sb).sum(1), 1e-12), np.where(_sb[:, 1] != 0, _sb[:, 1], 1e-12)
def bowl(P):
    """Distance to the shell of the bowl (positive outside the clay)."""
    if len(P) > 4000: return np.concatenate([bowl(P[i:i + 4000]) for i in range(0, len(P), 4000)])
    x, y = np.hypot(P[:, 0], P[:, 1])[:, None], P[:, 2][:, None]; wx, wy = x - _sa[:, 0], y - _sa[:, 1]; t = np.clip((wx * _sb[:, 0] + wy * _sb[:, 1]) / _sl, 0, 1); d = np.sqrt(((wx - t * _sb[:, 0]) ** 2 + (wy - t * _sb[:, 1]) ** 2).min(1))
    hit = (_sa[:, 1] > y) != (_sa[:, 1] + _sb[:, 1] > y); return np.where((hit & (x < _sa[:, 0] + wy / _sy * _sb[:, 0])).sum(1) % 2 == 1, -d, d)

# ------------------------------------------------------------------ ladle and bean
TIP = _c[-1]; CUP = TIP + A([.0800, -.0170, -.0480]); CUP_TILT = -7.; CUP_R, CUP_D = .0900, .0500        # centre of the circle of the lip; radius; depth inside
BEAN_R = A([.0460, .0370, .0360]); BEAN = CUP + A([.002, 0, -CUP_D + .0365])
