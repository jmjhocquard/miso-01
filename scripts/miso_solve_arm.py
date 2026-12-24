"""Solves the resting arm: finger pads on the belly, palm hovering, no penetration, low wrist bend.
blender -b --factory-startup --python scripts/miso_solve_arm.py -- [SEED]
Prints the constants used by miso_anim.py."""
import bpy, sys, os, math
import numpy as np
from mathutils import Matrix, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import miso_geo as G
seed = int(sys.argv[-1]) if sys.argv[-1].isdigit() else 0
rng = np.random.default_rng(seed)
V = G.mesh_sdf(lambda p: G.arm(p, 'R'), (-.54, -.20, .04), (-.09, .12, .45), .0042, 8)[0]
mir = np.array([-1.0, 1, 1])
c0, wr = G.SHOULDER['R'], G.WRIST * mir
sst = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
h_all = G.hand_local(V * mir)
far = np.linalg.norm(V - c0, axis=1) > .080
body = np.nonzero(far)[0][::14]
nrm = G.grad(lambda q: G.arm(q, 'R'), V[::2])
nrm = (nrm * mir) @ G.MITT_R
hl = h_all[::2]
pad = np.arange(0, len(V), 2)[(hl[:, 2] < -.055) & (hl[:, 2] > -.150) & (nrm[:, 1] > .80 * np.linalg.norm(nrm, axis=1)) & (hl[:, 0] > -.055)]
pad = pad[:: max(1, len(pad) // 90)]
r_all = np.linalg.norm(V - c0, axis=1)
root = np.nonzero((r_all > .055) & (r_all <= .080))[0][::2]           # where the arm leaves its ball: it may lean on the cup's rim, not sink into the body
idx = np.concatenate([body, pad, root])
P0, h = V[idx], h_all[idx, 2]
wa, wf, wm = G.arm_w(P0, 'R')
nb, nr = len(body), len(root)
quat = lambda e: Quaternion((0, 0, 1), math.radians(e[2])) @ Quaternion((0, 1, 0), math.radians(e[1])) @ Quaternion((1, 0, 0), math.radians(e[0]))
M3 = lambda q: np.array(q.to_matrix())
HM = np.diag(mir) @ G.MITT_R                     # hand axes in toy space for the right side
target = G.snap(G._body_core, [(-.165, -.185, .285)])[0]
fingers = np.array([.62, -.34, -.71])


def fk(a):
    qa, qm = quat(a[:3]), quat(a[3:])
    RA, RM = M3(qa), M3(qa @ qm)
    RF = M3(qa @ Quaternion().slerp(qm, .5))
    w = (wr - c0) @ RA.T + c0
    f = lambda p, R: (p - wr) @ R.T + w
    out = ((P0 - c0) @ RA.T + c0) * wa[:, None] + f(P0, RF) * wf[:, None] + f(P0, RM) * wm[:, None]
    return out, RM, w, math.degrees(qm.angle)


# the torso as it stands in the Hero pose (the chest leans towards this arm), from the last ./run.sh check
D = np.load(os.path.join(HERE, '..', 'review', 'check', 'motion.npz'))
MB = {n: D['poses'][D['pose_names'].tolist().index('POSE_Hero')][D['bones'].tolist().index(n)].astype(float) for n in ('body', 'chest', 'foot.L', 'foot.R', 'cup.L', 'cup.R')}
app = lambda a, p: p @ a[:3, :3].T + a[:3, 3]
s_ = np.linalg.norm(MB['chest'][:3, :3], axis=0)
SKIN = D['V:MISO_Body'].astype(float)
SKIN = SKIN[np.linalg.norm(SKIN - c0, axis=1) < .115][::3]
CHEST = np.eye(4)
CHEST[:3, :3] = MB['chest'][:3, :3] / s_ * s_.mean()
CHEST[:3, 3] = app(MB['chest'], c0[None])[0] - CHEST[:3, :3] @ c0
IB = {n: np.linalg.inv(m) for n, m in MB.items()}


def torso_w(V):
    wf, side, ch = 1 - sst(.112, .215, V[:, 2]), sst(-.05, .05, V[:, 0]), sst(.19, .33, V[:, 2])
    cup = {s: 1 - sst(.056, .110, np.linalg.norm(V - G.SHOULDER[s], axis=1)) for s in 'LR'}
    k = 1 - cup['L'] - cup['R']
    return {'body': k * (1 - wf) * (1 - ch) + 1e-9, 'chest': k * (1 - wf) * ch, 'foot.L': k * wf * side, 'foot.R': k * wf * (1 - side), 'cup.L': cup['L'], 'cup.R': cup['R']}


def rest(p):
    """Where points beside the posed torso lie beside the torso as sculpted."""
    p = app(CHEST, p)
    x = app(IB['chest'], p)
    for _ in range(4):
        w = torso_w(x)
        x = sum(app(IB[n], p) * w[n][:, None] for n in w)
    return x


# the hand itself was reviewed and stays where it is; only the way the arm gets there may change
KEEP = None
_, RM_, w_, b_ = fk(np.array([-80.3, -16.3, 49.0, 7.9, -11.7, -46.4]))
KEEP = ((RM_ @ HM @ np.array([0, .012, -.075])) + w_, RM_)
print('KEEP hand of the reviewed pose: palm', KEEP[0].round(3), 'wrist was', round(b_, 1))


def cost(a, full=False):
    p, RM, w, bend = fk(a)
    p = rest(p)
    pr = p[-nr:]
    g = G.body(pr)
    k = g < 0
    if k.any():                                    # real depth: the way to the nearest point of the skin
        g[k] = -np.sqrt(((pr[k][:, None] - SKIN[None]) ** 2).sum(2).min(1))
    sink = max(0, -.0075 - g.min())
    p = p[:-nr]
    d = np.minimum(G._body_core(p) - .0012, G.body(p))
    pen = max(0, .0004 - d.min())
    near = np.clip(d[nb:], 0, .05)
    palm = (RM @ HM @ np.array([0, .012, -.075])) + w
    fd = RM @ HM @ np.array([0, 0, -1.0])
    th = RM @ HM @ np.array([-1.0, 0, 0])
    J = 40000 * pen ** 2 + 30000 * sink ** 2 + 22 * near.mean() + 14 * np.sum((palm - target) ** 2) + .35 * (1 - fd @ fingers) + .10 * (1 - th[2]) + .0008 * max(0, bend - 20) ** 1.5 + .004 * max(0, bend - 36) ** 2 + (10 * np.sum((palm - KEEP[0]) ** 2) + .18 * (3 - np.trace(KEEP[1].T @ RM)) if KEEP else 0) + 2e-5 * np.sum(a[:3] ** 2)
    return (J, d.min(), near.mean(), bend, palm, fd, th, g.min()) if full else J


best = None
for r in range(3):
    a = np.array([-84.2, -22.6, 30.5, 20.7, -17.4, -33.2]) * rng.uniform(.6, 1.1) + rng.normal(0, 10, 6)
    s, J = 20.0, None
    J = cost(a)
    for i in range(520):
        b = a + rng.normal(0, s, 6) * (rng.random(6) < .6)
        K = cost(b)
        if K < J:
            a, J, s = b, K, min(30, s * 1.2)
        else:
            s = max(.25, s * .982)
    if best is None or J < best[0]:
        best = (J, a)
J, a = best
F = cost(a, True)
fmt = lambda e: 'dict(rx=%.1f, ry=%.1f, rz=%.1f)' % tuple(e)
print('SOLVED seed', seed, 'J', round(J, 4), 'REST_ARM_R =', fmt(a[:3]), 'REST_MITT_R =', fmt(a[3:]))
print('SOLVED seed', seed, 'min gap x1000', round(F[1] * 1000, 2), 'mean palm gap x1000', round(F[2] * 1000, 1), 'wrist', round(F[3], 1), 'root depth x1000', round(F[7] * 1000, 1), 'palm', F[4].round(3), 'fingers', F[5].round(2), 'thumb', F[6].round(2))
# pat: the same pose swung a little off the belly, the fingers trailing
FLEX = min((-5, 5), key=lambda f: (qm_ := quat(a[3:]) @ Quaternion((HM @ np.array([1.0, 0, 0])).tolist(), math.radians(f))).angle)
n = G.grad(G._body_core, F[4][None])[0]
ax = np.cross(F[4] - c0, n)
E = Quaternion(ax / np.linalg.norm(ax), math.radians(11))
pa = [math.degrees(v) for v in (E @ quat(a[:3])).to_euler('XYZ')]
qm = quat(a[3:])
pm = [math.degrees(v) for v in (qm @ Quaternion((HM @ np.array([1.0, 0, 0])).tolist(), math.radians(FLEX))).to_euler('XYZ')]
print('SOLVED seed', seed, 'PAT_ARM_R =', fmt(pa), 'PAT_MITT_R =', fmt(pm))
