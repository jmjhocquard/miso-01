"""The broth solver against closed-form values and against the copy that runs on the site. <python> scripts/tests/slosh_check.py [--golden OUT.json]"""
import sys, os, math, json; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build'))
import props, slosh
from slosh import Broth, G, DT
bad = []; say = lambda n, v, ok, want: (print(f'{n:<44}{v:<26}{want:<30}{"ok" if ok else "FAIL"}'), ok or bad.append(n))
F = props.floats()
b = Broth(); b.a[0] = .004; up = []; last = .004                                                              # free ringing of the first wave
for i in range(1, 1200):
    b.step((0, 0, G), (0, 0), 0, 0)
    if last < 0 <= b.a[0]: up.append(i * DT)
    last = b.a[0]
f = (len(up) - 1) / (up[-1] - up[0]); say('first wave, Hz', round(f, 3), abs(f - 2.3) < .03, '2.30')
t = math.radians(3); b = Broth()
for _ in range(120 * 8): b.step((G * math.sin(t), 0, G * math.cos(t)), (0, 0), 0, 0)
say('bowl tilted 3 degrees, wall height', round(b.a[1], 5), abs(b.a[1] + slosh.R * math.tan(t)) < 1e-4, f'{-slosh.R * math.tan(t):.5f} (level in the world)')
b = Broth(); b.push(.4, .008)
for i in range(120 * 6): b.step((0, 0, G), (0, 0), 0, 0)
say('six seconds after a push', f'{max(map(abs, b.a)):.1e}', max(map(abs, b.a)) < 1e-4, 'still, below 1e-4')
for hz in (30, 60, 144):                                                                                    # the site steps with a fixed clock: the picture rate must not matter
    def run(rate):
        b, c, done = Broth(F), 0., 0
        for k in range(int(rate * 2.5)):                                                                    # between two pictures the push is interpolated, as in stage/slosh.ts
            c += 1 / rate; p, q = (6 * math.sin(5 * j / rate) for j in (k, k + 1))
            while c >= DT - 1e-9: done += 1; u = min(1, max(0, done * DT * rate - k)); b.step((p + (q - p) * u, 0, G), (0, 0), 0, 0); c -= DT
        return b.a[1]
    d = abs(run(hz) - run(120)); say(f'{hz} pictures a second against 120', f'{d:.1e}', d < 2e-3, 'below 2e-3')
b = Broth(F); worst = 0
for i in range(600): b.step((40 * math.sin(i * .12), 30 * math.cos(i * .1), G * (1 + .6 * math.sin(i * .2))), (.01 * math.sin(i * .05), 0), .3 * math.sin(i * .03), .03 * math.sin(i * .04)); worst = max(worst, *(math.hypot(f['r'] * math.sin(f['q']) + f['x'], -f['r'] * math.cos(f['q']) + f['y']) + f['size'] - slosh.WALL * f['z'] for f in b.floats))
say('wild shaking, waves', round(sum(map(abs, b.a)), 4), all(math.isfinite(x) for x in b.a) and sum(math.hypot(b.a[2 * m], b.a[2 * m + 1]) for m in range(6)) <= slosh.LIMIT + 1e-9, f'finite, at most {slosh.LIMIT}'); say('wild shaking, outermost piece', round(worst, 4), worst < slosh.R + .003, f'inside the wall {slosh.R}, at its own height')
v0 = props.volume(0, 0); err = max(abs(props.volume(t, h) / v0 - 1) for t, h in zip(slosh.LEVEL_Z, slosh.LEVEL_H)); say('volume kept over his travel', f'{err:.1e}', err < 1e-3, 'below 1e-3'); print('volume', round(v0 * 18.1 ** 3), 'ml; level', dict(zip(slosh.LEVEL_Z, slosh.LEVEL_H)))
def golden():
    b = Broth(F); out = []
    for i in range(480):
        t = i * DT; b.step((5 * math.sin(4 * t), 3 * math.cos(3 * t), G + 8 * math.sin(6 * t)), (.006 * math.sin(3 * t), .004 * math.cos(2 * t)), .3 * math.sin(t), .02 * math.sin(2 * t), wide=1 + .10 * math.sin(1.5 * t)); i == 100 and b.push(.6, .006)
        if i % 60 == 59: out.append(dict(a=[round(x, 9) for x in b.a], level=round(b.level, 9), floats=[[round(f[k], 9) for k in ('x', 'y', 'z', 'tx', 'ty')] for f in b.floats]))
    return dict(constants=dict(R=slosh.R, WALL=slosh.WALL, LEVEL_Z=list(slosh.LEVEL_Z), LEVEL_H=slosh.LEVEL_H, BROTH=props.BROTH, BODY=[round(props.BODY_X, 5), round(props.BODY_Y, 5)], FLOATS=[list(f) for f in F], CURVE=list(slosh.CURVE), BULGE=slosh.BULGE, BELLY=slosh.BELLY), floats=F, states=out)
if '--golden' in sys.argv: json.dump(golden(), open(sys.argv[sys.argv.index('--golden') + 1], 'w'), indent=1)
print('RESULT', 'PASS' if not bad else 'FAIL ' + ', '.join(bad))
