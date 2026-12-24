"""Does the suite catch real faults? Plants known faults in a scratch copy of its input and demands a FAIL line for each.
usage: ./run.sh selftest      (needs a fresh ./run.sh check)      exits 1 if a planted fault goes unreported"""
import os, subprocess, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import miso_check as C
import miso_geo as G
DATA = os.path.join(HERE, '..', 'review', 'check')
z = dict(np.load(os.path.join(DATA, 'motion.npz')))
ix, names = {n: i for i, n in enumerate(z['bones'].tolist())}, z['pose_names'].tolist()
L, P = z['loop'].astype(np.float64), z['poses'].astype(np.float64)
z['loop'], z['poses'] = L, P


def turn(axis, deg, p):
    m = np.eye(4)
    m[:3, :3] = G.rot(axis, deg)
    m[:3, 3] = np.asarray(p) - m[:3, :3] @ np.asarray(p)
    return m


def move(*v):
    m = np.eye(4)
    m[:3, 3] = v
    return m


def after(f, bones, m):
    """Moves bones in the posed scene on 1-based loop frame f."""
    for b in bones:
        L[f - 1, ix[b]] = m @ L[f - 1, ix[b]]


def local(f, bone, m, chain=()):
    old = L[f - 1, ix[bone]].copy()
    new = old @ m
    for b in (bone, *chain):
        L[f - 1, ix[b]] = new @ np.linalg.inv(old) @ L[f - 1, ix[b]]


hero, crouch = names.index('POSE_Hero'), names.index('POSE_Test_Crouch')
pods = ('pod_1.L', 'pod_2.L', 'pod_3.L')
FAULTS = []                                                       # (what was planted, text its FAIL line must contain)


def fault(what, expect):
    FAULTS.append((what, expect))


for f in range(5, 25):
    local(f, 'lid.L', turn('X', 60, G.EYES['L']))
fault('upper lid rolled 60 deg too far', 'upper lids stay')
local(28, 'lid.R', turn('Y', 9, G.EYES['R']))
fault('upper lid sloped 9 deg across the lower lid', 'upper lid > lower lid')
L[29, ix['mouth']] = L[29, ix['mouth']] @ move(0, -.03, 0)
fault('mouth floats 5 mm in front of the face', 'mouth lies')
for f in range(50, 57):
    after(f, ['bean'], move(0, 0, .15))
fault('bean hangs 27 mm above the bowl', 'bean lies')
for f, a in [(100, 20)] + [(k, 40) for k in range(101, 111)] + [(111, 20)]:
    local(f, 'pod_1.L', turn('Y', -a, G.POD_CTRL['L'][0]), pods[1:])
fault('pod snaps 40 deg in two frames', 'no joint pops')
P[hero, ix['foot.L']] = move(-.15, 0, 0) @ P[hero, ix['foot.L']]
fault('one shoe inside the other', 'shoe > shoe')
z['T:MISO_Eye.L'] = z['T:MISO_Eye.L'][:, ::-1]
fault('eyeball turned inside out', 'Eye.L')
z['T:MISO_Pod.R'] = z['T:MISO_Pod.R'][:, ::-1]
fault('pod turned inside out', 'Pod.R')
after(12, ['bean'], move(.03, 0, -.02))
fault('bean pushed through the bowl wall', 'bean > bowl wall')
after(15, ['foot.R'], move(0, 0, -.004))
fault('shoe sinks 0.7 mm into the floor', 'sole > floor')
for f in range(118, 124):
    after(f, ['foot.L'], move(.0015 * (f - 117), 0, 0))
fault('planted shoe slides', 'do not slide')
after(130, ['arm.R', 'fore.R', 'mitt.R'], move(0, .012, 0))
fault('hand pressed into the belly', 'hand > torso')
after(20, ['bowl', 'bean'], move(0, 0, -.02))
fault('ladle slips off the stalk', 'stalk tip')
after(95, ['mitt.L'], move(.012, 0, 0))
fault('hand torn off the wrist', 'on their pivots')
P[crouch, ix['cup.L']] = P[crouch, ix['chest']]
P[crouch, ix['cup.R']] = P[crouch, ix['chest']]
fault('shoulder cup squashed away from the arm', 'shoulder cup')
after(110, pods, move(-.06, 0, 0))
fault('pod pushed into the skull', 'pod > skull')
L[78, ix['body']] = L[78, ix['body']] @ np.diag([.9, .9, 1, 1])
fault('body loses volume', 'body volume')
L[144, ix['head']] = move(0, 0, .001) @ L[144, ix['head']]
fault('loop does not close', 'loop closes')
V = z['V:MISO_Sole.R'].copy()
i = int(np.argmax(V[:, 1]))
V[np.linalg.norm(V - V[i], axis=1) < .01] += (0, .002, 0)
z['V:MISO_Sole.R'] = V
fault('dent in a sole', 'Sole.R')
W = z['V:MISO_Head']
m = z['print:MISO_Head'].copy()
m[np.linalg.norm(W - W[np.argmin(np.abs(m) + 9 * (np.abs(W[:, 0] - .12) + np.abs(W[:, 1] - .06)))], axis=1) < .012] = .2
z['print:MISO_Head'] = m
fault('bite out of the orange print edge', 'orange edge')
E = z['V:MISO_Eye.R'].astype(float)                          # two faults planted by the technical reviewer in the last round
z['V:MISO_Eye.R'] = G.EYES['R'] + (E - G.EYES['R']) * 1.12
fault('eyeball 12 percent too large for its lids', 'eye > lids')
after(107, [b for b in ix if b.split('.')[0].split('_')[0] in ('head', 'mouth', 'crest', 'bowl', 'bean', 'pod', 'lid', 'eye', 'lowlid')], move(0, 0, .03))
fault('whole head hops 5 mm for a single frame', 'never hop')
ALONE = []                                                    # faults that share a line of the report with another one are also measured on their own
m = np.load(os.path.join(DATA, 'motion.npz'))['print:MISO_Head'].copy()      # a slope that jumps in the drip's centre line moves the edge by a sixth of a millimetre
E = (W[:, 2] > .795) & (W[:, 1] > .03) & (W[:, 0] < -.03)
m[E] += .0009 / .024
r_ = C.rear_edge(W.astype(float), z['T:MISO_Head'], m.astype(float))[0]
ALONE.append(('step of 0.16 mm in the orange print edge', r_ < .030, f'tightest radius {r_:.3f} (>= 0.030)'))
# three faults planted by the technical reviewer; the suite of round 3 reported none of them
keep, L[:] = L.copy(), np.load(os.path.join(DATA, 'motion.npz'))['loop']
local(105, 'pod_1.L', turn('Y', -40, G.POD_CTRL['L'][0]), pods[1:])
r_ = max(C.joint_jerk(L, ix))
ALONE.append(('pod flicks 40 deg out for a single frame', r_[0] > 1 and r_[1] == 'pod_1.L', f'hardest change {r_[3]} deg per frame, {r_[1]} at f{r_[2]}'))
L[:] = keep
B, w = z['V:MISO_Body'], z['W:MISO_Body'].copy()
m = np.linalg.norm(B - B[np.argmax(B[:, 1])], axis=1) < .012
w[m] = 0
w[m, ix['mitt.L']] = 1
z['W:MISO_Body'] = w
fault('patch of the back follows the left hand', 'no skin tears')
H = z['V:MISO_Barrel_Hoop'].copy()
c = H.mean(0)
H[:, :2] = c[:2] + (H[:, :2] - c[:2]) * .88
z['V:MISO_Barrel_Hoop'] = H
fault('hoop shrunk 12 percent into the belly', 'hoop lies on')
C.init(os.path.join(DATA, 'motion.npz'))                      # a bone that shrinks to a fifth takes its skin with it
M = np.load(os.path.join(DATA, 'motion.npz'))['poses'][crouch].astype(float)
e_, l0 = C.edges('MISO_Pod.L')
short = lambda M: float((np.linalg.norm(np.diff(C.posed('MISO_Pod.L', M)[e_], axis=1)[:, 0], axis=1) / l0).min())
r0 = short(M)
M[ix['pod_3.L'], :3, :3] *= .2
r_ = short(M)
ALONE.append(('pod tip shrinks to a fifth', r0 >= C.SHRINK > r_, f'shortest edge {r_:.2f} times its rest length (>= {C.SHRINK}), {r0:.2f} without the fault'))
w = z['W:MISO_Arm.R'].copy()                                  # the weights of round 3: the wrist's turn reached the shoulder ball
h = G.hand_local(z['V:MISO_Arm.R'] * (-1, 1, 1))[:, 2]
t = lambda a, b: (lambda u: u * u * (3 - 2 * u))(np.clip((h - a) / (b - a), 0, 1))
a_, k_ = t(.045, .112), 1 - t(.004, .052)
w[:] = 0
w[:, ix['arm.R']], w[:, ix['mitt.R']] = a_ + 1e-9, np.minimum(k_, 1 - a_)
w[:, ix['fore.R']] = np.clip(1 - a_ - k_, 0, 1)
z['W:MISO_Arm.R'] = w
fault('wrist turn drags the skin of the shoulder ball', 'one rigid piece')
V = z['V:MISO_Arm.R'].astype(float)                           # the weights of round 4: the ball is rigid, but the arm beside it was dented
r = np.linalg.norm(V - G.SHOULDER['R'], axis=1)
V = V[r < .085]
sst = lambda a, b, x: (lambda u: u * u * (3 - 2 * u))(np.clip((x - a) / (b - a), 0, 1))
a_ = 1 - sst(.054, .125, r[r < .085])
k_ = np.minimum(1 - sst(.004, .060, G.hand_local(V * (-1, 1, 1))[:, 2]), 1 - a_)
r_ = 0
for M in np.concatenate([P, L]):
    X = {n: np.linalg.inv(M[ix['arm.R']]) @ M[ix[n]] for n in ('arm.R', 'fore.R', 'mitt.R')}
    r_ = max(r_, C.arm_push(V, sum((V @ X[n][:3, :3].T + X[n][:3, 3]) * w_[:, None] for n, w_ in zip(X, (a_, 1 - a_ - k_, k_)))))
ALONE.append(('half the wrist turn dents the upper arm', r_ > 12, f'skin pushed {r_:.1f} (<= 12)'))
out = os.path.join(DATA, 'mutants.npz')
np.savez(out, **z)
r = subprocess.run([sys.executable, os.path.join(HERE, 'miso_check.py'), out], capture_output=True, text=True)
bad = [x for x in r.stdout.splitlines() if x.startswith('FAIL')]
os.remove(out)
missed = 0
for what, expect in FAULTS:
    hit = next((x for x in bad if expect in x), None)
    missed += hit is None
    print(('caught  ' if hit else 'MISSED  ') + f'{what:44s} {(hit or expect)[6:110]}')
for what, hit, txt in ALONE:
    missed += not hit
    print(('caught  ' if hit else 'MISSED  ') + f'{what:44s} {txt}')
FAULTS += ALONE
if r.returncode == 0 or r.stderr.strip():
    print(r.stderr[-600:])
print(f'SELFTEST {"PASS" if not missed and r.returncode == 1 else "FAIL"}: {len(FAULTS) - missed} of {len(FAULTS)} planted faults reported')
sys.exit(1 if missed or r.returncode != 1 else 0)
