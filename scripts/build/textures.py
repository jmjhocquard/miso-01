"""Maps of the skin, computed per texel from the rest form. Step 1 bakes the rest position of the limit surface, step 2 is plain numpy.
blender -b scripts/blend/wip.blend --python scripts/build/textures.py -- OUTDIR [size]"""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
import skin
from skin import A, sstep, at, unit, EYES
def gpu():
    """Cycles on the graphics card, or on the processor when MISO_CPU=1 (another project may own the card)."""
    if os.environ.get('MISO_CPU') == '1': s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'CPU'; s.render.threads_mode = 'FIXED'; s.render.threads = 8; return s
    p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'HIP'; p.get_devices(); [setattr(d, 'use', d.type == 'HIP') for d in p.devices]; s = bpy.context.scene; s.render.engine = 'CYCLES'; s.cycles.device = 'GPU' if any(d.use for d in p.devices) else 'CPU'; return s
def bake(ob, size, outputs, level=3, margin=12):
    """Bakes values of the rest mesh (attributes or position) into float images."""
    s = gpu(); s.cycles.samples = 1; s.render.bake.margin = margin; s.render.bake.margin_type = 'EXTEND'; mods = {m.name: (m.show_render, m.show_viewport) for m in ob.modifiers}; res = []
    for m in ob.modifiers:
        if m.type == 'ARMATURE': m.show_render = m.show_viewport = False
        if m.type == 'SUBSURF': keep = m.render_levels; m.render_levels = level; sub = m
    mat = bpy.data.materials.new('bake'); t = mat.node_tree; t.nodes.clear(); o = t.nodes.new('ShaderNodeOutputMaterial'); e = t.nodes.new('ShaderNodeEmission'); t.links.new(e.outputs[0], o.inputs[0]); img = t.nodes.new('ShaderNodeTexImage'); t.nodes.active = img; old = [x for x in ob.data.materials]; ob.data.materials.clear(); ob.data.materials.append(mat); hidden = ob.hide_render; ob.hide_render = False
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    for out in outputs:
        im = bpy.data.images.new('b', size, size, alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; img.image = im
        if out == 'position': n = t.nodes.new('ShaderNodeNewGeometry'); t.links.new(n.outputs['Position'], e.inputs[0])
        elif out == 'normal': n = t.nodes.new('ShaderNodeNewGeometry'); t.links.new(n.outputs['Normal'], e.inputs[0])
        else:
            c = t.nodes.new('ShaderNodeCombineXYZ'); t.links.new(c.outputs[0], e.inputs[0])
            for k, a in enumerate(out): n = t.nodes.new('ShaderNodeAttribute'); n.attribute_name = a; t.links.new(n.outputs['Fac'], c.inputs[k])
        bpy.ops.object.bake(type='EMIT', use_clear=True); px = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(px); res.append(px.reshape(size, size, 4)); bpy.data.images.remove(im)
    ob.data.materials.clear(); [ob.data.materials.append(m) for m in old]; ob.hide_render = hidden; bpy.data.materials.remove(mat); sub.render_levels = keep
    for m in ob.modifiers: m.show_render, m.show_viewport = mods[m.name]
    return res
def form_coords(P):
    """Angle around the axis (degrees, following the lobes) and length on the axis for points of the bulb and stalk."""
    n = len(P); s = P[:, 2].copy(); hi = np.where(s > .44)[0]; C = skin._c[::6]; L = skin._l[::6]
    for i in range(0, len(hi), 60000): k = hi[i:i + 60000]; d = ((P[k][:, None, :].astype(np.float32) - C[None].astype(np.float32)) ** 2).sum(2); s[k] = L[d.argmin(1)]
    for _ in range(3): c = at(skin._c, s[hi]); T = unit(at(skin._T, s[hi])); s[hi] += ((P[hi] - c) * T).sum(1) * .9
    d = P - at(skin._c, s); return np.degrees(np.arctan2((d * unit(at(skin._X, s))).sum(1), (d * unit(at(skin._F, s))).sum(1) / skin.DEPTH(s))) - 13 * sstep(.55, .78, s), s, np.linalg.norm(d, axis=1)
def polygon(x, y, pts, r):
    """Signed distance to a polygon with rounded corners, positive inside."""
    p = A(pts); d = np.full(x.shape, 9., np.float32); sg = np.ones(x.shape, np.float32)
    for i in range(len(p)):
        a, b = p[i], p[i - 1]; ex, ey = b - a; wx, wy = x - a[0], y - a[1]; t = np.clip((wx * ex + wy * ey) / (ex * ex + ey * ey), 0, 1); d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2); c1, c2, c3 = y >= a[1], y < b[1], ex * wy > ey * wx; f = (c1 & c2 & c3) | (~c1 & ~c2 & ~c3); sg = np.where(f, -sg, sg)
    return -(sg * np.sqrt(d)) + r
EX, EYL = -.0942, EYES[1].p[2]
INNER = [(.130, .765), (.060, .728), (.006, .690), (-.0190, .640), (-.0290, .575), (-.0315, .520), (-.0315, EYL - .0230)]
OUTER = [(-.1480, EYL - .0230), (-.1930, EYL - .0050), (-.2250, EYL + .0280), (-.2300, EYL + .0600), (-.2130, EYL + .0840), (-.1830, EYL + .1080), (-.1500, .620), (-.1560, .665), (-.1900, .705), (-.2500, .740), (-.3200, .765)]
SPINE = [(-.1000, .765), (-.0480, .715), (-.0350, .650), (-.0265, .550), (-.0170, .400), (-.0085, .100), (.0085, .100), (.0170, .400), (.0265, .550), (.0350, .650), (.0480, .715), (.1000, .765)]
_flat = {}
def rounded(name, pts, x, s, sig=.0048):
    """Outline drawn on a flat sheet (arc length, height), blurred and cut again: every corner gets one radius, and the blur gives the distance to the edge."""
    if name not in _flat:
        h = .0011; X, S = np.meshgrid(np.arange(-.38, .20, h), np.arange(.04, .86, h)); m = (polygon(X, S, pts, 0) > 0).astype(np.float32); k = np.exp(-.5 * (np.arange(-18, 19) * h / sig) ** 2); k /= k.sum()
        for ax in (0, 1): m = np.apply_along_axis(lambda v: np.convolve(np.pad(v, 18, mode='edge'), k, 'valid'), ax, m)
        from statistics import NormalDist
        q = np.linspace(.0005, .9995, 2001); z = A([NormalDist().inv_cdf(v) for v in q]); _flat[name] = np.interp(m, q, z) * sig
    G = _flat[name]; u, v = np.clip((x + .38) / .0011, 0, G.shape[1] - 1.01), np.clip((s - .04) / .0011, 0, G.shape[0] - 1.01); i, j = v.astype(int), u.astype(int); a, b = v - i, u - j; return (G[i, j] * (1 - b) + G[i, j + 1] * b) * (1 - a) + (G[i + 1, j] * (1 - b) + G[i + 1, j + 1] * b) * a
def mark_distance(az, s):
    """Distance to the edge of the dipped red, positive inside: stalk, mask over the right eye, spine at the back."""
    x = np.radians(az) * .24; curve = lambda q: [tuple(p[:2]) for p in skin.catmull([(a, b, 0, 0) for a, b in q], 14)]; m = rounded('mask', curve(INNER) + curve(OUTER), x, s); back = np.radians(((az + 13 * sstep(.55, .78, s)) % 360) - 180) * .24; b = rounded('spine', curve(SPINE[:6]) + curve(SPINE[6:]), back, s); collar = s - (.744 + .0030 * np.sin(np.radians(az * 2 + 30))); return smooth_max([m, b, np.clip(collar, -.016, .016)], .010)
def smooth_max(v, k):
    a = v[0]
    for b in v[1:]: a = np.maximum(a, b) + np.maximum(k - np.abs(a - b), 0) ** 2 / (4 * k)
    return a
def noise(P, f, seed=0):
    """Smooth value noise in space, no seams."""
    q = P * f + seed * 17.13; i = np.floor(q).astype(np.int64); u = q - i; u = u * u * (3 - 2 * u); h = lambda a, b, c: ((np.sin((a * 127.1 + b * 311.7 + c * 74.7 + seed * 53.3) % 6283.185) * 43758.5453) % 1.0)
    r = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1): r = r + h(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz) * (u[:, 0] if dx else 1 - u[:, 0]) * (u[:, 1] if dy else 1 - u[:, 1]) * (u[:, 2] if dz else 1 - u[:, 2])
    return r.astype(np.float32) * 2 - 1
def save(path, a, colour=False, bits=8):
    h, w = a.shape[:2]; im = bpy.data.images.new('o', w, h, alpha=False, float_buffer=bits > 8); im.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'; px = np.ones((h, w, 4), np.float32); px[..., :3] = a if a.ndim == 3 else a[..., None]; im.pixels.foreach_set(px.ravel()); s = bpy.context.scene.render.image_settings; im.file_format = 'PNG'; im.filepath_raw = path; im.save(); bpy.data.images.remove(im)
def seal(path, n=512):
    """The mark of the maker, 16 cm of wall seen flat: a half-closed eye for the nought, a plain one beside it. Signed distance, .5 at the edge, .01 to each side."""
    v = (np.arange(n) + .5) / n * .16 - .08; X, Y = np.meshgrid(v, v); el = lambda x, y, a, b: (1 - np.sqrt((x / a) ** 2 + (y / b) ** 2)) * min(a, b); cap = lambda x0, y0, x1, y1, r: r - np.hypot(X - x0 - (t := np.clip(((X - x0) * (x1 - x0) + (Y - y0) * (y1 - y0)) / ((x1 - x0) ** 2 + (y1 - y0) ** 2 + 1e-12), 0, 1)) * (x1 - x0), Y - y0 - t * (y1 - y0))
    ring = np.minimum(el(X + .021, Y, .0245, .0345), -el(X + .021, Y + .004, .0135, .0215)); lid = np.minimum(el(X + .021, Y, .0200, .0290), Y - .0030); nought = np.maximum(ring, lid); one = np.maximum(cap(.0300, -.0290, .0300, .0290, .0054), cap(.0300, .0290, .0175, .0195, .0044)); save(path, np.clip(np.maximum(nought, one) / .02 + .5, 0, 1), bits=16)
def skin_maps(ob, out, size=2048):
    t0 = time.time(); pos, att = bake(ob, size, ['position', ('s_line', 'edge_ink', 'mouth')]); print('bake', round(time.time() - t0, 1), 's'); cover = pos[..., 3] > 0; P = pos[cover][:, :3].astype(float); arm = att[cover][:, 0] < .02; ink, mouth = att[cover][:, 1], att[cover][:, 2]; az, s, r = form_coords(P); d = np.where(arm, -.05, mark_distance(az, s)); m = np.full((size, size), -.05, np.float32); m[cover] = d
    save(os.path.join(out, 'skin_mark.png'), np.clip(m / .064 + .5, 0, 1), bits=16); np.savez_compressed(os.path.join(out, 'skin_fields.npz'), cover=cover, P=P.astype(np.float32), az=az.astype(np.float32), s=s.astype(np.float32), arm=arm, ink=ink, mouth=mouth, d=d.astype(np.float32)); print('MAPS', size, 'cover', round(cover.mean(), 3), round(time.time() - t0, 1), 's')
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; os.makedirs(a[0], exist_ok=True); seal(os.path.join(a[0], 'seal.png')); import hashlib
    me = bpy.data.objects['skin'].data; uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); here = os.path.dirname(os.path.abspath(__file__))
    key = hashlib.sha1(uv.tobytes() + co.tobytes() + b''.join(open(os.path.join(here, f), 'rb').read() for f in ('textures.py', 'skin.py')) + ' '.join(a[1:2]).encode()).hexdigest(); kf = os.path.join(a[0], 'skin_mark.key')
    if os.path.exists(kf) and open(kf).read() == key and os.path.exists(os.path.join(a[0], 'skin_mark.png')): print('MAPS up to date'); sys.exit(0)      # the maps belong to one layout: any change of form or UV bakes them again
    skin_maps(bpy.data.objects['skin'], a[0], int(a[1]) if len(a) > 1 else 2048); open(kf, 'w').write(key)
