"""Where a hand must hold the rim so that the arm goes round the body and never through it.
The hand stays with the bowl and the shoulder goes with the body. When he turns or rises, the straight way from one to the other leads through his belly. Then the hand walks along the rim, like anybody's would.
Plain numbers, no Blender: python scripts/build/arms.py [clip,clip] prints what every clip needs."""
import sys, os, math
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import numpy as np, skin, props, textures
from curves import value
from skin import SHO, ELB, WRI, UL, FL, _p, _k, _T
A = np.array; P0 = A([0, 0, .19]); THICK = .0090                                                             # middle of the body; how far the middle line of the arm keeps from the skin
FOLLOW, DROP = .72, .052                                                                                     # the shoulder comes down to the hand by this share, at most by this much
def euler(rx, ry, rz):
    a, b, c = np.radians([rx, ry, rz]); X = A([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]]); Y = A([[math.cos(b), 0, math.sin(b)], [0, 1, 0], [-math.sin(b), 0, math.cos(b)]]); Z = A([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]]); return Z @ Y @ X
_m = (WRI - SHO) / np.linalg.norm(WRI - SHO); _b = (ELB - SHO) - _m * ((ELB - SHO) @ _m); POLE = ELB + _b / np.linalg.norm(_b) * .20
HANG = dict(L=.10, R=0.)                                                                                      # how far an elbow hangs at rest: his left forearm lies on the rim, the shoulder is no handle
def lower(b, sd):
    """How far the shoulder comes down when he rises above a hand that stays."""
    up = b['z'] + .20 * (b['sq'] - 1) - sd * .19 * math.sin(math.radians(b['ry'])) - .04 * math.sin(math.radians(b['rx'])) - b['dz']; return min(FOLLOW * up * up / (up + .012), DROP) if up > 0 else 0.
def arm(b, sd, az, r, z):
    """Shoulder, elbow, wrist in the axes of the bowl. b: channels of the body, shoulder included."""
    f = A([sd, 1, 1]); R = euler(b['rx'], b['ry'], b['rz']); w = 1 / math.sqrt(b['sq']); S = A([w, w, b['sq']]); go = lambda p: P0 + A([b['x'], b['y'], b['z']]) + R @ (S * (p * f - P0)); v = b['s']; o = SHO * f; back = A([o[0], o[1], 0]); back = back / np.linalg.norm(back)
    s = go(SHO) + R @ (back * .44 * v + A([0, 0, v - lower(b, sd)])); a = math.radians(az); h = A([r * math.sin(a), -r * math.cos(a), z]); d = h - s; n = min(np.linalg.norm(d), (UL + FL) * .999); u = d / np.linalg.norm(d); p = go(POLE + A([0, 0, b.get('e', 0.)])) - s; p = p - u * (p @ u); p = p / max(np.linalg.norm(p), 1e-9); c = (UL * UL + n * n - FL * FL) / (2 * n); e = s + u * c + p * math.sqrt(max(UL * UL - c * c, 0)); return s, e, h, R, S
def room(b, sd, az, r, z):
    """Smallest distance of the arm from the skin of the bulb, from the middle of the upper arm to the wrist. Negative: inside."""
    s, e, h, R, S = arm(b, sd, az, r, z); return clear(s, e, h, lambda q: ((q - P0 - A([b['x'], b['y'], b['z']])) @ R) / S + P0)
def clear(s, e, h, home):
    """The same for three joints from anywhere, with home() leading into the axes of the resting body."""
    q = np.concatenate([s + (e - s) * np.linspace(.62, 1, 5)[:, None], e + (h - e) * np.linspace(.1, 1, 10)[:, None]]); q = home(q); return float((np.hypot(q[:, 0], q[:, 1] / .91) - np.interp(q[:, 2], _p[_k:, 0], _p[_k:, 1])).min())
WALL, OVER = props.SEC, .0175                                                                                 # the middle line of the arm keeps this distance from the bowl wall: the arm rests on the lip, not in it
def over(s, e, h):
    """Smallest distance of the upper arm and the forearm from the wall of the bowl. The hand is left out: it holds the rim."""
    q = np.concatenate([s + (e - s) * np.linspace(.5, 1, 6)[:, None], e + (h - e) * np.linspace(.08, .8, 9)[:, None]]); return float(-textures.polygon(np.hypot(q[:, 0], q[:, 1]), q[:, 2], WALL, 0).max())
def smooth(a, loop, w=9):
    k = np.hanning(w + 2)[1:-1]; k /= k.sum(); return np.convolve(np.pad(a, w // 2, mode='wrap' if loop else 'edge'), k, 'valid')
STEPS = np.arange(-45, 61, 3)
def walk(at, n, grip, loop=False, lip='', own={}, droop={}):
    """For both hands and every frame: extra azimuth and lift. at(channel, frame) gives a channel.
    own: hands whose way along the rim is written in the clip, with the keys of the elbow. droop: how far an elbow hangs below the place found here. Every frame gets the room for all steps along the rim. The cheapest way through the clip wins, with a price on speed, so nothing jumps and no step leads through the body."""
    out = {}; X = STEPS; go = .55 * ((X[:, None] - X[None]) / 6.) ** 2 + 1e3 * (np.abs(X[:, None] - X[None]) > 6)
    for S, sd in (('L', 1), ('R', -1)):
        cost = np.zeros((n + 1, len(X))); rooms = np.zeros_like(cost); put = []
        for i in range(n + 1):
            b = {k: at(k, i) for k in ('x', 'y', 'z', 'rx', 'ry', 'rz', 'sq')}; b.update(s=at('s' + S, i), dz=at(S + 'dz', i)); put.append((b, at(S + 'az', i), grip[S]['r'] + at(S + 'dr', i), grip[S]['z'] + at(S + 'dz', i))); q = put[-1]
            rooms[i] = [max(min(room(dict(b, e=e), sd, q[1] + sd * a, q[2], q[3]), over(*arm(dict(b, e=e), sd, q[1] + sd * a, q[2], q[3])[:3]) - .0045) for e in (0, .08, .16)) if S in lip else room(b, sd, q[1] + sd * a, q[2], q[3]) for a in X]
        cost = (np.maximum(0, THICK + .0015 - np.minimum(rooms, np.minimum(np.pad(rooms, ((0, 0), (0, 1)), mode='edge')[:, 1:], np.pad(rooms, ((0, 0), (1, 0)), mode='edge')[:, :-1]) + .003)) / .0012) ** 2 + .02 * (X / 6.) ** 2; cost[0] += 1e4 * (X != 0); cost[n] += 1e4 * (X != 0); cost = cost + 1e6 * (X != 0) * (S in own); best = cost[0]; back = []
        for i in range(1, n + 1): t = best[:, None] + go; k = t.argmin(0); back.append(k); best = t[k, np.arange(len(X))] + cost[i]
        k = int(best.argmin()); way = [k]
        for q in reversed(back): k = int(q[k]); way.append(k)
        way = A(way[::-1]); end = np.minimum(1, np.minimum(np.arange(n + 1), n - np.arange(n + 1)) / 4.); a = smooth(X[way].astype(float), loop) * end; v = np.abs(np.gradient(a)); lift = .016 * np.minimum(1, v / 4.) * end
        up = np.zeros(n + 1)                                                                                 # the elbow rises until the arm lies free on the lip
        for i, (q, x, l) in enumerate(zip(put, a, lift)):
            if over(*arm(dict(q[0], dz=q[0]['dz'] + l), sd, q[1] + sd * x, q[2], q[3] + l)[:3]) < OVER:              # as much as serves both: free of the lip, and still outside the body
                U = np.arange(0, .19, .02); z = [min(over(*arm(dict(q[0], dz=q[0]['dz'] + l, e=u), sd, q[1] + sd * x, q[2], q[3] + l)[:3]) - .0145, room(dict(q[0], dz=q[0]['dz'] + l, e=u), sd, q[1] + sd * x, q[2], q[3] + l) - .0060, .003) - .004 * u for u in U]; up[i] = U[int(np.argmax(z))]
        up = A([float(value(own[S], i)) for i in range(n + 1)]) if S in own else smooth(up, loop, 5) * end
        if HANG[S]:                                                                                          # hangs where there is room for it, and rises in time where there is not
            may = np.zeros(n + 1); H = np.arange(0, HANG[S] + .001, .02)
            for i, (q, x, l) in enumerate(zip(put, a, lift)):
                for h in H:
                    j = arm(dict(q[0], dz=q[0]['dz'] + l, e=up[i] - h), sd, q[1] + sd * x, q[2], q[3] + l)[:3]
                    if h and (over(*j) < .0215 or room(dict(q[0], dz=q[0]['dz'] + l, e=up[i] - h), sd, q[1] + sd * x, q[2], q[3] + l) < .0125): break
                    may[i] = h
            t = np.arange(n + 1); low_ = A([min(may[max(0, i - k):i + k + 1]) for i in t for k in [min(7, i, n - i)]]); up = up - A([low_[max(0, i - k):i + k + 1] @ (w := np.hanning(2 * k + 3)[1:-1]) / w.sum() for i in t for k in [min(6, i, n - i)]])
        if S in droop: up = up - A([float(value(droop[S], i)) for i in range(n + 1)])
        left = A([room(dict(q[0], dz=q[0]['dz'] + l, e=r), sd, q[1] + sd * x, q[2], q[3] + l) for q, x, l, r in zip(put, a, lift, up)]); free = A([over(*arm(dict(q[0], dz=q[0]['dz'] + l, e=r), sd, q[1] + sd * x, q[2], q[3] + l)[:3]) for q, x, l, r in zip(put, a, lift, up)]); out[S] = (sd * a, lift, a, left, up, free)
    low = ''.join(S for S in 'LR' if out[S][5].min() < .0145 and S not in lip)                              # an arm that still lies in the lip: again, and this time the lip counts for every step
    low = ''.join(S for S in low if S not in own); return walk(at, n, grip, loop, lip + low, own, droop) if low else out
if __name__ == '__main__':
    import clips, re
    grip = eval(re.search(r'^GRIP = (.*)$', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pose.py'), encoding='utf-8').read(), re.M)[1])
    for c in (sys.argv[1].split(',') if len(sys.argv) > 1 else clips.CLIPS):
        n, K, o = clips.CLIPS[c](); ch = {k: K.get(k, [(0, v), (n, v)]) for k, v in clips.REST.items()}; w = walk(lambda k, f: float(value(ch[k], f)), n, grip, o.get('loop', False), own=o.get('own', {}), droop=o.get('droop', {})); print('ARMS', c, {S: dict(walk=round(float(np.abs(a).max()), 1), at=int(np.abs(a).argmax()), fastest=round(float(np.abs(np.diff(a)).max()), 1), least_room=round(float(m.min()), 4), at_=int(m.argmin()), elbow=round(float(u.max()), 4), lip=round(float(v.min()), 4), at__=int(v.argmin())) for S, (a, l, d, m, u, v) in w.items()})
