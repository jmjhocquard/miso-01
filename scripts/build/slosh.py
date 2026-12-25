"""The broth as six damped standing waves in the ring between body and bowl, plus a level that holds the volume, plus the things that float on it.
Pure Python, no Blender. web/src/stage/slosh.ts is the same solver line by line; scripts/tests/slosh_check.py holds both to one set of numbers.
Azimuth q: 0 is the front (-y), +90 degrees his left (+x). Heights in units of the toy, 1 unit = 18.1 cm."""
import math
G = 54.2                                                                                                     # 9.81 m/s2 in units of the toy
HZ, ZETA = (2.3, 3.26, 3.98, 4.6, 5.2, 5.8), (.06, .08, .10, .12, .14, .16)
R, WALL, MEAN, GAP = .2925, .13, .2530, .0850                                                                # radius of the wall at rest, its lean, middle radius and width of the ring
LEAN = .2      # leaning, he hangs over the water: so much of the way he leans is added at the top of a piece
SLIDE, NEAR = 1.6, .002      # radians a second at most, for a piece that is caught; so much earlier it starts
BODY, CURVE, BULGE, BELLY = (.2125, .1934), (.172, 13.43), .005, .45                                                   # his outline at rest; how the wall rounds off below the surface; he is wider at the top of a piece than at the water, and wider where a wave stands higher
PUSH, LIMIT, ROOM, DT = .85, .036, .036, 1 / 120                                                                         # share of a sideways move of the body that shows as a rise in front of it; largest sum of the waves; height left under the rim at rest, edge of the broth included; step
LEVEL_Z, LEVEL_H = (-.050, -.040, -.030, -.020, -.010, 0., .010, .020, .036, .062, .090), [0.] * 11           # body travel against level, filled by props.py from the real sections
def interp(x, xs, ys):
    if x <= xs[0]: return ys[0]
    for i in range(1, len(xs)):
        if x <= xs[i]: return ys[i - 1] + (ys[i] - ys[i - 1]) * (x - xs[i - 1]) / (xs[i] - xs[i - 1])
    return ys[-1]
def wall(z):
    """Inner radius of the bowl, z above the surface at rest."""
    return R + (WALL + (CURVE[0] + CURVE[1] * z) * z) * z
def skin(ux, uy, x, y, turn, wide):
    """From the middle of the bowl to his skin at the surface, in the direction u. His outline is an ellipse around (x, y)."""
    c, s = math.cos(turn), math.sin(turn); a, b = BODY[0] * wide, BODY[1] * wide; p, q, m, n = (ux * c + uy * s) / a, (uy * c - ux * s) / b, (x * c + y * s) / a, (y * c - x * s) / b
    k, h = p * p + q * q, p * m + q * n; return (h + math.sqrt(max(0., h * h - k * (m * m + n * n - 1)))) / k
class Broth:
    def __init__(s, floats=()):
        s.a, s.v = [0.] * 12, [0.] * 12; s.level = 0.; s.seen = None                                          # a[2m-2] cosine, a[2m-1] sine of the mode m
        s.floats = [dict(q=math.radians(q), r=r, size=size, low=low, x=0., y=0., vx=0., vy=0., z=0., vz=0., tx=0., ty=0.) for q, r, size, low in floats]
    def push(s, q, h, spread=.35):
        """Something raises (h > 0) or draws down the surface at the azimuth q: hand, bean, drop."""
        for m in range(1, 7): k = h * 2 * spread / math.sqrt(math.pi) * math.exp(-(m * spread) ** 2 / 4) * .5; s.a[2 * m - 2] += k * math.cos(m * q); s.a[2 * m - 1] += k * math.sin(m * q)
    def step(s, acc, body, turn, travel, dt=DT, wide=1.):
        """acc: acceleration of the bowl minus gravity, in the axes of the bowl (0, 0, G at rest). body: middle of the body at the surface (x, y). turn: his turn in the bowl. travel: how far he is lifted. wide: his outline at the surface against the resting one."""
        ax, ay, an = acc; e2 = .0098; now = (body[0], body[1], -e2 * math.cos(2 * turn), -e2 * math.sin(2 * turn)); s.level = interp(travel, LEVEL_Z, LEVEL_H)
        if s.seen: d = [p - q for p, q in zip(now, s.seen)]; s.a[0] -= PUSH * d[1]; s.a[1] += PUSH * d[0]; s.a[2] += PUSH * d[2]; s.a[3] += PUSH * d[3]      # he is not round: turning pushes the second wave
        s.seen = now; n = max(.3 * G, min(2 * G, an)); goal = (R * ay / n, -R * ax / n)
        for i in range(12):
            m = i // 2; w = 2 * math.pi * HZ[m]; s.v[i] += -w * w * (n / G) * (s.a[i] - (goal[i] if m == 0 else 0.)) * dt; s.v[i] *= math.exp(-2 * ZETA[m] * w * dt); s.a[i] += s.v[i] * dt
        size = sum(math.hypot(s.a[2 * m], s.a[2 * m + 1]) for m in range(6))
        most = max(.002, min(LIMIT, ROOM - s.level))
        if size > most: k = most / size; s.a = [x * k for x in s.a]; s.v = [x * k for x in s.v]                # beyond this the soup would jump or run over the rim: drops do that, not the surface
        for f in s.floats:
            x, y = f['r'] * math.sin(f['q']) + f['x'], -f['r'] * math.cos(f['q']) + f['y']; h, sx, sy = s.at(x, y); w = 2 * math.pi * .45; k = math.exp(-2.4 * dt)
            f['vx'] = (f['vx'] + (-.30 * G * (sx + ax / n) - w * w * f['x']) * dt) * k; f['vy'] = (f['vy'] + (-.30 * G * (sy + ay / n) - w * w * f['y']) * dt) * k; f['x'] += f['vx'] * dt; f['y'] += f['vy'] * dt      # slides down the slope, comes back slowly
            x, y = f['r'] * math.sin(f['q']) + f['x'], -f['r'] * math.cos(f['q']) + f['y']; r = math.hypot(x, y); lo = skin(x / r, y / r, body[0], body[1], turn, wide) + LEAN * max(0., x * body[0] + y * body[1]) / r + f['size'] + BULGE + BELLY * (f['z'] - s.level); hi = wall(f['z'] - f['low']) - f['size'] - .001; r2 = max(lo, min(hi, r)) if lo < hi else hi + (lo - hi) / 4
            if r2 != r: x, y = x * r2 / r, y * r2 / r; f['x'], f['y'] = x - f['r'] * math.sin(f['q']), y + f['r'] * math.cos(f['q']); u = (f['vx'] * x + f['vy'] * y) / (r2 * r2); f['vx'] -= u * x; f['vy'] -= u * y      # stopped by skin or wall
            if lo + NEAR > hi:                                                                                             # caught between him and the bowl: it slides to the side where there is more room, and is pushed under
                x, y = f['r'] * math.sin(f['q']) + f['x'], -f['r'] * math.cos(f['q']) + f['y']; r = math.hypot(x, y); c, n_ = math.cos(.15), math.sin(.15); ux, uy = x / r, y / r
                g = (skin(ux * c - uy * n_, ux * n_ + uy * c, body[0], body[1], turn, wide) - skin(ux * c + uy * n_, uy * c - ux * n_, body[0], body[1], turn, wide)) / .3; q = -max(-SLIDE, min(SLIDE, 60 * g)) * min(1., (lo + NEAR - hi) / .002) * dt
                f['x'] -= y * q; f['y'] += x * q
            w = 2 * math.pi * 2.6; f['vz'] = (f['vz'] + w * w * (h + s.level - 2 * max(0., lo - hi) - f['z']) * dt) * math.exp(-2 * .45 * w * dt); f['z'] += f['vz'] * dt; k = 1 - math.exp(-dt / .09); f['tx'] += (sx - f['tx']) * k; f['ty'] += (sy - f['ty']) * k
    def at(s, x, y):
        """Height of the waves and their slope at a place of the bowl."""
        r = max(math.hypot(x, y), 1e-6); q = math.atan2(x, -y); h = s.a[0] * -y / R + s.a[1] * x / R; dq = 0.
        for m in range(2, 7): c, n = math.cos(m * q), math.sin(m * q); h += s.a[2 * m - 2] * c + s.a[2 * m - 1] * n; dq += m * (s.a[2 * m - 1] * c - s.a[2 * m - 2] * n)
        return h, s.a[1] / R + dq * -y / (r * r), -s.a[0] / R + dq * x / (r * r)
