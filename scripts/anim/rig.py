"""MISO v4, the skeleton in its rest pose and the weights of every part. Plain numpy, no Blender: the solver (puppet.py), the master file (model.py) and the tests read the same numbers.
Every bone has a head and three axes (x, y along the bone, z). His left is +x and carries the suffix _L.
Only end bones are scaled (belly, torso, leg, pupil, mouth), and `face`, whose children may squash with it."""
import os, sys, math
from collections import OrderedDict
sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build')]
import numpy as np
import form
from form import A, unit, SHO, ELB, WRI, UL, FL, HX, HZ, FWD, EYES, MOUTH, MOUTH_N, MOUTH_W
from fields import sstep
I3 = np.eye(3); SIDES = (('L', 1.), ('R', -1.)); FL3 = lambda p, s: A(p, float) * A([s, 1, 1])
class Bone:
    __slots__ = ('name', 'parent', 'p', 'R', 'len', 'deform')
    def __init__(b, *a): b.name, b.parent, b.p, b.R, b.len, b.deform = a
BONES = OrderedDict()
def frame(y, z):
    """Axes with y along the bone and z as close as possible to the wanted direction."""
    y = unit(A(y, float)); z = A(z, float); z = unit(z - y * (z @ y)); return np.stack([np.cross(y, z), y, z], 1)
def bone(name, parent, p, R=I3, length=.05, deform=True): BONES[name] = Bone(name, parent, A(p, float), A(R, float), length, deform); return name
ST = [.600, .655, .715, .785, .860, .940, 1.020, 1.100, form.SEND]                                         # joints of neck and stalk, lengths on the centre line
PEL, CHE, FACE = A([0, 0, .150]), A([0, 0, .290]), A([0, 0, .360])
LIPS = OrderedDict((('lip_L', (1., 0.)), ('lip_R', (-1., 0.)), ('lip_up', (0., 1.)), ('lip_up_L', (.7071, 1.)), ('lip_up_R', (-.7071, 1.)), ('lip_lo', (0., -1.)), ('lip_lo_L', (.7071, -1.)), ('lip_lo_R', (-.7071, -1.))))
LOOP = ('lip_L', 'lip_up_L', 'lip_up', 'lip_up_R', 'lip_R', 'lip_lo_R', 'lip_lo', 'lip_lo_L')                          # once round the mouth, 45 degrees apart
MF = np.stack([A([1., 0, 0]), -MOUTH_N, np.cross(MOUTH_N, A([1., 0, 0]))], 1)                               # axes of the mouth: side, back, up
FROOT = {1: ((.0440, .0225, .001), (.0630, .0316, .0015), (.0915, .0452, 0)), 2: ((.0490, -.0005, .001), (.0700, -.0005, .0015), (.1020, -.0005, 0)), 3: ((.0120, .0200, -.0045), (.0235, .0402, -.0073), (.0410, .0660, -.0114)), 4: ((.0430, -.0228, .001), (.0605, -.0324, .0015), (.0865, -.0466, 0))}      # first, middle, thumb, last
FLOATS = [('tofu', 24, .286, 20), ('leek', -8, .300, 75), ('tofu', -58, .290, -35), ('leek', 58, .296, 10), ('wakame', -96, .284, -80), ('leek', 128, .290, 40), ('tofu', 172, .286, 205), ('leek', -140, .300, 0)]      # kind, bearing, distance from the middle, own turn
BROW_A, BROW_Z = 16.5, .474 + form.UP
def brow_place(a, z):
    p, n = form.surf(A(float(a)), A(form.u_at(z))), form.normal(A(float(a)), A(form.u_at(z))); x = unit(np.cross([0, 0, 1.], n)); return p, np.stack([x, -n, np.cross(n, x)], 1)
SWING = (('delt_', 1 / 3), ('delt2_', 2 / 3))                                                                # two helpers share the swing of the upper arm: the shoulder turns like a root, not like a ball in a socket
BEND = (('bend1_', .25), ('bend_', .50), ('bend2_', .75))                                                 # three helpers on the soft curve through the elbow
def build():
    BONES.clear(); bone('ground', None, (0, 0, 0), deform=False); bone('miso', 'ground', (0, 0, 0), deform=False); bone('pelvis', 'miso', PEL, deform=False); bone('belly', 'pelvis', PEL); bone('chest', 'pelvis', CHE, deform=False); bone('torso', 'chest', CHE); bone('face', 'chest', FACE, deform=False)
    for S, s in SIDES:
        e = EYES[int(s)]; bone('socket_' + S, 'face', e.c, e.M); bone('eye_' + S, 'socket_' + S, e.c, e.M); bone('pupil_' + S, 'eye_' + S, e.c, e.M); bone('lid_up_' + S, 'socket_' + S, e.c, e.M); bone('lid_lo_' + S, 'socket_' + S, e.c, e.M); bone('brow_' + S, 'face', *brow_place(BROW_A * s, BROW_Z), .02)
    for n, (t, u) in LIPS.items(): bone(n, 'face', MOUTH + MF @ A([t * MOUTH_W, 0, .0016 * u * math.sqrt(1 - t * t)]), MF, .015)
    for S, s in SIDES: c = FL3(form.CHEEK, s); n = unit(c * A([1, 1, 0])); x = unit(np.cross([0, 0, 1.], n)); bone('cheek_' + S, 'face', c, np.stack([x, -n, np.cross(n, x)], 1), .03)
    bone('mouth', 'face', MOUTH, MF, .03); bone('tongue', 'mouth', MOUTH + MF @ A([0, .026, -.004]), MF, .02)
    J = [form.at(form._c, A(s)) for s in ST]; par = 'chest'
    for i in range(len(J) - 1): par = bone(f'stalk_{i + 1}', par, J[i], frame(J[i + 1] - J[i], (0, -1, 0)), float(np.linalg.norm(J[i + 1] - J[i])))
    bone('ladle', par, form.TIP); bone('sip', 'ladle', form.CUP); bone('bean', 'ladle', form.BEAN)
    for S, s in SIDES:
        sh, el, wr = (FL3(p, s) for p in (SHO, ELB, WRI)); hx, hz, fw = FL3(HX, s), FL3(HZ, s), FL3(FWD, s); inn = sh - unit(sh * A([1, 1, 0])) * .070
        bone('shoulder_' + S, 'chest', inn, frame(sh - inn, (0, 0, 1)), .07); R = frame(el - sh, (0, 0, 1)); [bone(b + S, 'shoulder_' + S, sh, R, UL * .4) for b, _ in SWING]; bone('upper_' + S, 'shoulder_' + S, sh, R, UL); R2 = swing(R, wr - el); [(lambda q: bone(b + S, 'upper_' + S, q[0], swing(R, q[1]), .025))(form.bent(sh, unit(el - sh), unit(wr - el), UL, FL, t)) for b, t in BEND]; bone('fore_' + S, 'upper_' + S, el, R2, FL); H = frame(hx, hz); bone('twist_' + S, 'fore_' + S, el * .45 + wr * .55, R2, FL * .45); bone('wrist_' + S, 'fore_' + S, wr, H, .02); bone('hand_' + S, 'fore_' + S, wr, H, .045)
        for f, pts in FROOT.items():
            P = [wr + hx * q[0] + fw * q[1] + hz * q[2] for q in pts]; zf = hz if f != 3 else unit(hz + fw * .55 - hx * .3); bone(f'f{f}a_{S}', 'hand_' + S, P[0], frame(P[1] - P[0], zf), float(np.linalg.norm(P[1] - P[0]))); bone(f'f{f}b_{S}', f'f{f}a_{S}', P[1], frame(P[2] - P[1], zf), float(np.linalg.norm(P[2] - P[1])))
    for S, s in SIDES: hip, ank, ball = (FL3(p, s) for p in (form.HIP, form.ANK, form.BALL)); bone('leg_' + S, 'pelvis', hip, frame(ank - hip, (0, -1, 0)), float(np.linalg.norm(ank - hip))); bone('foot_' + S, 'miso', ank); bone('toes_' + S, 'foot_' + S, ball)
    bone('bowl', 'ground', (0, 0, 0)); bone('broth', 'bowl', (0, 0, form.BROTH))
    for i, (k, a, r, _) in enumerate(FLOATS): bone(f'float_{i}', 'bowl', (r * math.sin(math.radians(a)), -r * math.cos(math.radians(a)), form.BROTH))
    return BONES
def swing(R, d):
    """The axes R turned by the smallest rotation that lays their y on d."""
    a, b = R[:, 1], unit(A(d, float)); v = np.cross(a, b); c = float(a @ b)
    if c < -.9999: v = R[:, 0]; return R @ A([[1, 0, 0], [0, -1, 0], [0, 0, -1.]])
    K = A([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return (np.eye(3) + K + K @ K / (1 + c)) @ R
build()

# ------------------------------------------------------------------ weights
def _hat(x, knots):
    """Smooth shares of the stations on a line; they add up to one."""
    W = np.zeros((len(x), len(knots))); k = A(knots); i = np.clip(np.searchsorted(k, x) - 1, 0, len(k) - 2); t = np.clip((x - k[i]) / (k[i + 1] - k[i]), 0, 1); t = t * t * (3 - 2 * t); r = np.arange(len(x)); W[r, i] = 1 - t; W[r, i + 1] += t; return W
ROOT = form.surf0(A(form.ARM_A), A(form.row(form.SH_ROW)))
def _line(x, knots):
    """Straight shares of the stations on a line: the limb bends evenly from one to the next."""
    k = A(knots, float); W = np.zeros((len(x), len(k))); i = np.clip(np.searchsorted(k, x) - 1, 0, len(k) - 2); t = np.clip((x - k[i]) / (k[i + 1] - k[i]), 0, 1); r_ = np.arange(len(x)); W[r_, i] = 1 - t; W[r_, i + 1] += t; return W
def skin_weights(V, Q, F):
    """Name of the bone -> share per point."""
    n = len(V); W = {}; add = lambda b, w: W.__setitem__(b, W.get(b, np.zeros(n)) + w); arm = F['arm']; body = np.ones(n); d2 = ((V[:, None] - form._c[None, ::6]) ** 2).sum(2); s = form._l[::6][d2.argmin(1)]; s = np.where(V[:, 2] < .56, V[:, 2], s)
    # arms: how much of a point follows the shoulder, the upper arm, the forearm, the hand
    for S, sg in SIDES:
        on = arm * sg > 0; P = V * A([sg, 1, 1]); t = np.where(on, np.where(F['digit'] > 0, UL + FL + .06, F['arm_s']), 0.); side = P[:, 0] > 0
        # body, shoulder, two helpers that swing along by one and two thirds, upper arm, three helpers through the soft elbow, forearm, its twist, half bend at the wrist, hand: one after the other down the limb
        root = np.linalg.norm(P - ROOT, axis=1); K = _line(t, (.012, .026, .044, .064)); sh = np.where(on, K[:, 0] * .46, np.where(side, .46 * (1 - sstep(.030, .115, root)), 0.)); dl = np.where(on, K[:, 0] * .26 + K[:, 1], np.where(side, .26 * (1 - sstep(.030, .090, root)), 0.)); d2_ = np.where(on, K[:, 2], 0.); w1 = np.where(on, K[:, 3], 0.); keep = 1 - sh - dl - d2_ - w1
        B_ = _line(t, (UL - form.SOFT * .92, UL - form.SOFT / 2, UL, UL + form.SOFT / 2, UL + form.SOFT * .92)); tri = lambda m, w: np.clip(1 - np.abs(t - m) / w, 0, 1) ** 1.0; e = B_[:, 4]; wr = tri(UL + FL - .002, .018) * .80 * on; w = sstep(UL + FL - .011, UL + FL + .009, t) * on; tw = sstep(UL + form.SOFT * .5, UL + FL * .90, t)
        add('shoulder_' + S, sh); add('delt_' + S, dl); add('delt2_' + S, d2_); add('upper_' + S, w1 * B_[:, 0]); [add(b_ + S, w1 * B_[:, 1 + k_]) for k_, (b_, _) in enumerate(BEND)]; add('fore_' + S, w1 * e * (1 - w) * (1 - wr) * (1 - tw)); add('twist_' + S, w1 * e * (1 - w) * (1 - wr) * tw); add('wrist_' + S, w1 * e * wr); hand = w1 * e * w * (1 - wr); q = (P - WRI) @ form.HAND
        for f, (a, b, c_) in FROOT.items():
            a, b, c_ = A(a), A(b), A(c_); me = (F['digit'] == f) & on; d1 = unit(b - a); x = (q - a) @ d1; L = np.linalg.norm(b - a); wa = np.where(me | (on & (F['digit'] == 0) & (np.abs((q - a) @ A([-d1[1], d1[0], 0])) < .016) & (f != 3)), sstep(-.019, .019, x), 0.) * (1. if f != 3 else sstep(.004, .034, np.linalg.norm(q - a * A([.6, .5, 1]), axis=1))); wb = np.where(me, sstep(L - .014, L + .014, x), 0.); add(f'f{f}a_{S}', hand * wa * (1 - wb)); add(f'f{f}b_{S}', hand * wa * wb); hand = hand * (1 - wa)
        add('hand_' + S, hand); body = np.where(on | side, body * keep, body)
    # legs: the skin of the underside gives way a little round the hip, then leg, foot and toes take over. More than this and a lifted leg pulls a dent into the belly, or a corner between the legs
    turn_ = math.radians(form.FOOT_TURN); fd = A([math.sin(turn_), -math.cos(turn_), 0])
    for S, sg in SIDES:
        on = F['leg'] * sg > 0; P = V * A([sg, 1, 1]); ls = np.where(on, F['leg_s'], 0.); hip = np.hypot(P[:, 0] - form.HIP[0], P[:, 1] - form.HIP[1]); w = np.where(on, .30 + .70 * sstep(0, .50, ls), np.where((arm == 0) & (P[:, 0] > 0) & (V[:, 2] < .22), .30 * (1 - sstep(.070, .130, hip)), 0.)); ft = np.where(on, sstep(.62, 1.10, ls), 0.); toe = np.where(on, sstep(-.014, .014, (P - form.BALL) @ fd), 0.) * sstep(.95, 1.2, ls)
        add('leg_' + S, w * (1 - ft)); add('foot_' + S, w * ft * (1 - toe)); add('toes_' + S, w * ft * toe); body = body * (1 - w)
    # bulb and stalk
    k = [.120, .300]; low = 1 - sstep(.115, .245, s); H = _hat(s, [ST[0] - .055] + ST[:-1]); nk = sstep(ST[0] - .060, ST[0] - .001, s); add('belly', body * low); add('torso', body * (1 - low) * (1 - nk) * 1.)
    H = _hat(s, [(a + b) / 2 for a, b in zip(ST[:-1], ST[1:])])
    for i in range(len(ST) - 1): add(f'stalk_{i + 1}', body * nk * H[:, i])
    # face: the rims of the eyes go with the sockets, the cheeks lift with a smile, a brow pulls a little skin along
    front = (arm == 0) & (V[:, 1] < -.05) & (V[:, 2] > .22) & (V[:, 2] < .56)
    for S, sg in SIDES:
        P = V * A([sg, 1, 1]); mine = front & (P[:, 0] > .012); e = EYES[1]; l = e.local(P); r = np.hypot(l[:, 0] / form.EYE_SQ[0], l[:, 2] / form.EYE_SQ[2]); w = np.where(mine, 1 - sstep(form.EYE_RIM + .0005, form.EYE_RIM + .020, r), 0.) * .96; add('socket_' + S, w); body = body * (1 - w); far = np.linalg.norm((P - form.CHEEK) / A([1.15, 1.2, .95]), axis=1); w = np.where(mine, .78 * np.exp(-(far / .038) ** 2), 0.) * (1 - w); w[w < .01] = 0; add('cheek_' + S, w); body = body * (1 - w); bp = BONES['brow_' + S].p; w = np.where(mine, .32 * np.exp(-(np.linalg.norm(V - bp, axis=1) / .020) ** 2), 0.); w[w < .01] = 0; add('brow_' + S, w); body = body * (1 - w)
    # mouth: the lip bones share the lips along the line, the room behind follows them and the mouth bone
    # and the skin round the mouth gives way over a hand's breadth: the chin drops with a wide mouth instead of folding over the lip
    l = (V - MOUTH) @ MF; x, y = l[:, 0] / MOUTH_W, l[:, 2]; room = F['mouth'] > 0; near = np.hypot(np.maximum(np.abs(x) - 1, 0) * MOUTH_W, y); L = np.where(y < 0, .088, .050); give = np.where(front & ~room, 1 - sstep(.004, 1., near / L) if False else (1 - np.clip(near / L, 0, 1)) ** 2 * (1 + 2 * np.clip(near / L, 0, 1)), 0.); ring = (F['lip'] >= .999) & ~room; lip = np.where(room, F['lip'], np.where(ring, 1., give)); held = 1 - W.get('socket_L', 0) - W.get('socket_R', 0); lip = np.where(room | ring, lip, lip * held); lip[lip < .012] = 0
    lt, ly = np.where(room | ring, F['lip_t'], x), np.where(room | ring, F['lip_y'], y / (.0085 + 1.1 * MOUTH_W * np.maximum(np.abs(x) - .92, 0))); ph = np.arctan2(ly, lt) / (math.pi / 4) % 8; k = np.round(ph).astype(int); f = ph - k; W0 = {b: np.zeros(n) for b in LOOP}; r = np.arange(n)      # a closed curve through eight points without a corner between them
    for o, w in ((-1, .5 * (.5 - f) ** 2), (0, .75 - f * f), (1, .5 * (.5 + f) ** 2)):
        for q, b in enumerate(LOOP): W0[b] += np.where((k + o) % 8 == q, w, 0.)
    m = (lip > 0) | (F['mouth'] > 0); deep = np.where(F['mouth'] > 0, 1 - lip, 0.); hold = np.where(F['mouth'] > 0, 0., 1 - lip)
    for b in W: W[b] = np.where(m, W[b] * hold, W[b])
    for b, w in W0.items(): add(b, np.where(m, w * lip, 0.))
    add('mouth', np.where(m, deep, 0.)); return smooth(W, Q, F)
def smooth(W, Q, F, rounds=4):
    """Evens the shares between neighbours round the shoulders, the hips and the waist, where different fields meet."""
    n = len(F['arm']); E = np.unique(np.sort(np.concatenate([Q[:, [i, (i + 1) % 4]] for i in range(4)]), axis=1), axis=0); names = list(W); M = np.stack([W[b] for b in names], 1); free = (F['digit'] == 0) & (F['palm'] == 0) & (F['lip'] < .999) & (F['mouth'] == 0) & (F['arm_s'] < UL * .62) & (F['eye'] == 0) & (F['foot'] == 0); deg = np.maximum(np.bincount(E.ravel(), minlength=n), 1)[:, None]
    knuckle = (F['digit'] > 0) | ((F['palm'] > 0) & (F['arm_s'] > UL + FL * .8))
    for _ in range(2): S = np.zeros_like(M); np.add.at(S, E[:, 0], M[E[:, 1]]); np.add.at(S, E[:, 1], M[E[:, 0]]); M[knuckle] = (.6 * M + .4 * S / deg)[knuckle]
    for _ in range(rounds): S = np.zeros_like(M); np.add.at(S, E[:, 0], M[E[:, 1]]); np.add.at(S, E[:, 1], M[E[:, 0]]); M[free] = (.5 * M + .5 * S / deg)[free]
    top = np.argsort(-M, 1)[:, 4:]; np.put_along_axis(M, top, 0., 1); M[M < .004] = 0; M /= M.sum(1, keepdims=True); return {b: M[:, i] for i, b in enumerate(names) if M[:, i].any()}
if __name__ == '__main__':
    import cage
    V, Q, F = cage.build(); W = skin_weights(V, Q, F); M = np.stack(list(W.values()), 1); print(len(BONES), 'bones,', len(W), 'on the skin; sum', M.sum(1).min(), M.sum(1).max(), 'most influences', (M > 0).sum(1).max())
