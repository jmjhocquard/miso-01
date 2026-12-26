"""All pictures that go on MISO and on his bowls, computed with numpy: colour, shading (R open sky, G roughness, B metal) and normals.
The master file in Blender, the site and the download show the same pictures. python maps.py bowls [id ...]   (the skin is painted from model.py, which knows its unwrap)"""
import os, sys, math, json
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import numpy as np
import form, parts, bowls, paint
from fields import sstep
from bowls import save, fbm, TAU
A = np.array; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); TEX = os.path.join(ROOT, 'textures'); hexlin = parts.lin
def srgb(c): c = np.clip(c, 0, 1); return np.where(c <= .0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - .055)
def blend(c, col, w): return c + (col - c) * w[..., None]
def normals(h, sx, sy):
    """Normal picture from heights; sx, sy: size of a pixel in the world. Rows run upwards."""
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * sx); gy = np.gradient(h, axis=0) / sy; n = np.stack([-gx, -gy, np.ones_like(h)], -1); return n / np.linalg.norm(n, axis=-1, keepdims=True) * .5 + .5
def read(path):
    """Reads back a picture written by save()."""
    import zlib, struct
    d = open(path, 'rb').read(); w, h = struct.unpack('>II', d[16:24]); p, raw = 8, b''
    while p < len(d): n, t = struct.unpack('>I4s', d[p:p + 8]); raw += d[p + 8:p + 8 + n] if t == b'IDAT' else b''; p += 12 + n
    return np.frombuffer(zlib.decompress(raw), np.uint8).reshape(h, 1 + w * 3)[:, 1:].reshape(h, w, 3)[::-1].astype(np.float32) / 255
# ------------------------------------------------------------------ bowls. The picture follows the whole section: under the foot, outside, lip and inside above the broth, the rest
S = A(form.SEC); s_, i0, i1 = parts.bowl_v(); i2 = next(i for i in range(i1, len(S)) if S[i, 1] < form.BROTH - .03); STOPS = ([s_[0], s_[i0], s_[i1], s_[i2], s_[-1]], [0, .070, .800, .965, 1.])
arc = np.r_[0, np.cumsum(np.linalg.norm(np.diff(S, axis=0), axis=1))]
def v_of(k): return np.interp(s_[k], *STOPS)                                                              # height in the picture of a point of the section
def bowl_maps(ed, W=2048, H=1024, out=None):
    out = out or os.path.join(TEX, 'bowls'); v = (np.arange(H) + .5) / H; s = np.interp(v, STOPS[1], STOPS[0]); y = s - s_[i0]; a = np.interp(s, s_, arc); r = np.maximum(np.interp(a, arc, S[:, 0]), .03); z = np.interp(a, arc, S[:, 1]); outside = (v > STOPS[1][1]) & (v < STOPS[1][2]); inside = v >= STOPS[1][2]
    m = read(os.path.join(TEX, 'bowls', ed['id'] + '.png')); k = m.shape[1] // W; m = m.reshape(m.shape[0], W, k, 3).mean(2); row = np.clip(y / bowls.Q * m.shape[0] - .5, 0, m.shape[0] - 1.001); f = np.floor(row).astype(int); t = (row - f)[:, None, None]; m = m[f] * (1 - t) + m[f + 1] * t; m = m * outside[:, None, None] ; ink, sec, rel = m[..., 0], m[..., 1], m[..., 2]
    X, Yv = np.meshgrid((np.arange(W) + .5) / W * TAU, np.clip(y, 0, bowls.Q - .001)); col = lambda key: hexlin(ed[key]); n1, n2 = fbm(X, Yv, 7, 71), fbm(X, Yv, 60, 81); zz = np.broadcast_to(z[:, None], X.shape); o = np.broadcast_to(outside[:, None], X.shape); inn = np.broadcast_to(inside[:, None], X.shape); arcl = np.broadcast_to(a[:, None], X.shape)
    pool = np.clip(ed.get('mottle', .1) * (sstep(.35, .75, n1) * .75 + sstep(.45, .8, n2) * .35), 0, 1); low = sstep(.105, .045, zz) * .55; c = np.ones((*X.shape, 3)) * col('ground'); c = blend(c, col('pool'), np.clip(pool + low * (ed['coat'] > 0), 0, 1)); c = blend(c, col('ink'), ink); c = blend(c, col('second'), sec)
    ci = np.ones_like(c) * col('inside'); ci = blend(ci, ci[0, 0] * .72, sstep(.30, .16, zz) * .8 + pool * .4); c = np.where(inn[..., None], ci, c); lipw = .0105 + .0045 * (n1 - .5) + .003 * (n2 - .5); c = blend(c, col('lip'), sstep(lipw + .0015, lipw - .0015, np.abs(arcl - arc[i1] - .002)) * .92)
    edge = .034 + .010 * (n1 - .5) + .004 * (n2 - .5); bare = np.where(inn, 0., sstep(edge + .0012, edge - .0012, zz)); clay = col('clay') * (1 - .22 * sstep(.4, .8, n2))[..., None]; c = blend(c, clay, bare)      # the foot stays unglazed
    grain = np.random.default_rng(1).random(X.shape); grain = (grain + np.roll(grain, 1, 0) + np.roll(grain, 1, 1) + np.roll(grain, (1, 1), (0, 1))) / 4; matt = float(ed['rough'] > .5)
    rough = ed['rough'] + ink * ed.get('ink_rough', 0.) + .05 * (n2 - .5); rough = np.where(inn, .22 + .3 * matt * .6, rough); rough = rough + (.86 - rough) * bare; metal = sec * ed.get('metal', 0.); rough = rough + (.24 - rough) * metal
    h = rel * ed.get('relief', 0.) + grain * (.00022 * matt + .0005 * bare) - ink * .00018 * (1 - matt) + bare * -.0011 + .0016 * n1 * (1 - matt); sx, sy = TAU * r[:, None] / W, np.gradient(a)[:, None]; N = normals(h, sx, np.maximum(sy, 1e-5)); sky = np.where(inn, .55 + .45 * sstep(.20, .345, zz), 1 - .55 * sstep(.055, .0, zz) * 1.) * (1 - .25 * sstep(.02, 0, rel) * (ed.get('relief', 0) > .004) * o)
    save(os.path.join(out, ed['id'] + '_base.png'), srgb(c)); save(os.path.join(out, ed['id'] + '_orm.png'), np.stack([sky, np.clip(rough, .04, 1), metal], -1)); save(os.path.join(out, ed['id'] + '_nrm.png'), N)
def relief(ed, az, sec):
    """How far a point of the bowl (bearing in degrees, index on the section) stands out: ribs, hoops and squares are real form, not only shading."""
    if ed['id'] not in ('barrel', 'kabocha'): return np.zeros(len(az))
    m = read(os.path.join(TEX, 'bowls', ed['id'] + '.png'))[..., 2]; m = (np.roll(m, 2, 0) + m + np.roll(m, -2, 0)) / 3; y = s_[sec] - s_[i0]; on = (sec > i0) & (sec < i1); j = np.clip((y / bowls.Q * m.shape[0]).astype(int), 0, m.shape[0] - 1); x = ((np.radians(az) + math.pi) / TAU * m.shape[1]).astype(int) % m.shape[1]; top = float(np.median(m)); fade = sstep(0, .10, y) * sstep(bowls.Q, bowls.Q - .10, y); return np.where(on, (m[j, x] - top) * ed['relief'] * fade, 0.)
# ------------------------------------------------------------------ skin
def raster(UV, val, size):
    """UV: triangles x 3 x 2, val: triangles x 3 x n. Fills the picture and tells which pixels are covered."""
    P = UV * size - .5; lo = np.maximum(np.floor(P.min(1)).astype(int), 0); hi = np.minimum(np.ceil(P.max(1)).astype(int), size - 1); w, h = (hi - lo + 1).T; n = w * h; out = np.zeros((size, size, val.shape[2]), np.float32); hit = np.zeros((size, size), bool); order = np.argsort(n)
    for part_ in np.array_split(order, max(1, int(n.sum() / 3e6))):
        t = np.repeat(part_, n[part_]); k = np.arange(len(t)) - np.repeat(np.r_[0, np.cumsum(n[part_])[:-1]], n[part_]); x, y = lo[t, 0] + k % w[t], lo[t, 1] + k // w[t]; a, b, c = P[t, 0], P[t, 1], P[t, 2]; D = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (b[:, 1] - a[:, 1]) * (c[:, 0] - a[:, 0]); D = np.where(np.abs(D) < 1e-12, 1e-12, D)
        v = ((x - a[:, 0]) * (c[:, 1] - a[:, 1]) - (y - a[:, 1]) * (c[:, 0] - a[:, 0])) / D; q = ((b[:, 0] - a[:, 0]) * (y - a[:, 1]) - (b[:, 1] - a[:, 1]) * (x - a[:, 0])) / D; u = 1 - v - q; ok = (u > -.02) & (v > -.02) & (q > -.02); t, x, y, u, v, q = (z[ok] for z in (t, x, y, u, v, q)); out[y, x] = val[t, 0] * u[:, None] + val[t, 1] * v[:, None] + val[t, 2] * q[:, None]; hit[y, x] = True
    return out, hit
def spill(img, hit, rounds=14):
    """Lets the colour of the borders run a few pixels outwards."""
    img, hit = img.copy(), hit.copy()
    for _ in range(rounds):
        acc, n = np.zeros_like(img), np.zeros(hit.shape, np.float32)
        for d in ((0, 1), (0, -1), (1, 0), (-1, 0)): m = np.roll(hit, d, (0, 1)); acc += np.roll(img, d, (0, 1)) * m[..., None]; n += m
        new = ~hit & (n > 0); img[new] = acc[new] / n[new][:, None]; hit |= new
    return img, hit
SK = {k: hexlin(v) for k, v in dict(cream='#F4E8CF', warm='#DDBB86', red='#D8361A', deep='#B32411', thin='#F0823E', blush='#F2947A', mouth='#6B1B1A', lip='#A8443A', wood='#B4631F').items()}
def skin_maps(V, T, UV, AO, mouth, lipline, size=2048, out=TEX):
    """V points, T triangles, UV per corner, AO open sky per point, mouth and lipline per point."""
    val = np.concatenate([V[T], AO[T][..., None], mouth[T][..., None], lipline[T][..., None]], 2).astype(np.float32); G, hit = raster(UV, val, size); P = G[hit][:, :3].astype(float); ao, mo, li = G[hit][:, 3], G[hit][:, 4], G[hit][:, 5]; az, s, r = paint.around(P); sd = paint.glaze(P); sd = np.where((mo > .02), -1., sd); red = sstep(-.0006, .0006, sd); fib = paint.fibre(P); warm = paint.warmth(P); bl = paint.blush(P)
    rnd = np.random.default_rng(2); K, ph = rnd.normal(0, 1, (22, 3)), rnd.uniform(0, 6.28, 22); K = K / np.linalg.norm(K, axis=1)[:, None] * rnd.uniform(9, 46, 22)[:, None]; cloud = sum(np.sin(P @ k + p) / math.sqrt(22) for k, p in zip(K, ph)) * .7
    c = np.ones((len(P), 3)) * SK['cream']; c = blend(c, SK['warm'], np.clip(.72 * warm + .10 * sstep(-.2, 1.2, cloud) + .16 * sstep(.25, .9, fib), 0, 1)); c = blend(c, SK['blush'], bl * .68); g = np.ones_like(c) * SK['red']; g = blend(g, SK['deep'], np.clip(.30 * sstep(-.3, 1.1, cloud) + .25 * sstep(.2, 1., fib), 0, 1)); g = blend(g, SK['thin'], sstep(.0060, .0002, sd) * .75); knuckle = sstep(form.SEND - .115, form.SEND - .015, s) * (s > .8); g = blend(g, SK['wood'], knuckle); c = blend(c, g, red)
    c = blend(c, SK['lip'], np.clip(li, 0, 1) * .75); c = blend(c, SK['mouth'], sstep(.05, .6, mo)); rough = .56 + .05 * cloud - red * .27 + .10 * bl * (1 - red); rough = rough - .15 * sstep(.05, .6, mo); h = fib * .00022 + .0010 * sstep(-.0012, .0022, sd) + .00016 * cloud
    grain = rnd.random((size, size)).astype(np.float32); grain = (grain + np.roll(grain, 1, 0) + np.roll(grain, 1, 1) + np.roll(grain, (1, 1), (0, 1))) / 4; I = np.zeros((size, size, 7), np.float32); I[hit] = np.c_[c, ao, rough, h, np.clip(sd, -paint.RANGE, paint.RANGE)]; I, full = spill(I, hit); I[~full, :3] = SK['cream']; I[~full, 3] = 1; H = I[..., 5] + grain * .00010 * (1 - .8 * sstep(-.001, .001, I[..., 6]))
    a3 = .5 * np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1).sum(); e1, e2 = UV[:, 1] - UV[:, 0], UV[:, 2] - UV[:, 0]; a2 = .5 * np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]).sum(); px = math.sqrt(a3 / a2) / size; N = normals(H, px, px)
    save(os.path.join(out, 'skin_base.png'), srgb(I[..., :3])); save(os.path.join(out, 'skin_orm.png'), np.stack([I[..., 3], np.clip(I[..., 4], .05, 1), sstep(-.0006, .0006, I[..., 6])], -1)); save(os.path.join(out, 'skin_nrm.png'), N); return dict(cover=round(float(hit.mean()), 3), pixel=px)
if __name__ == '__main__':
    for e in json.load(open(os.path.join(ROOT, 'data', 'editions.json'), encoding='utf8')):
        if len(sys.argv) < 3 or e['id'] in sys.argv[2:]: bowl_maps(e); print(e['id'])
