"""His box: a lift-off lid of printed board, a tray that holds the bowl, and the pictures of it. A drawing of a box; nothing here has been folded or printed.
blender -b scripts/blend/miso_v3.blend --python scripts/build/box.py -- OUTDIR name[,name]|all [scale] [samples]        pictures
blender -b scripts/blend/miso_v3.blend --python scripts/build/box.py -- OUT.glb glb                                      the box alone as a model
The artwork comes from scripts/design/box/art.mjs. Sizes in toy heights (one is 18.1 cm)."""
import sys, os, math, time
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix
import anim, lookdev, pose, props, plates
W, D, H, T, LID, GAP = .970, .830, 1.020, .0115, .220, .003                                                   # outside of the base, its height, thickness of the board (2.1 mm), height of the lid, air under it
LW, LD = W + 2 * (T + GAP), D + 2 * (T + GAP); PAD, DECK = .030, .170; ART = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'textures', 'box')
SHIFT = (-.0315, 0., T + PAD)                                                                                 # he stands in it with the same room on both sides
def loop(w, d, r, arc=6):
    """Rounded rectangle from the back corner on the viewer's left, down that side, along the front, up the other side and along the back. Points and their place in the wrap."""
    P, U = [], []; hw, hd = w / 2, d / 2; per = 2 * (w + d); mark = [0, d, d + w, 2 * d + w, per]
    for k, (cx, cy, a) in enumerate(((-hw + r, hd - r, 90), (-hw + r, -hd + r, 180), (hw - r, -hd + r, 270), (hw - r, hd - r, 0))):
        for i in range(arc + 1): t = math.radians(a + 90 * i / arc); P.append((cx + r * math.cos(t), cy + r * math.sin(t))); U.append((mark[k] + (i / arc - .5) * 2 * r * (1 if k or i > arc / 2 else 1)) / per)
    return P, U
def shell(name, w, d, h, floor, mats, col, r=.010, soft=.0035):
    """An open box of board: printed outside, plain inside, the cut edge of the board on top. floor 'low' is a base, 'high' a lid."""
    me = bpy.data.meshes.new(name); ob = bpy.data.objects.new(name, me); col.objects.link(ob); [me.materials.append(m) for m in mats]; bm = bmesh.new(); uv = bm.loops.layers.uv.new('UVMap'); out, U = loop(w, d, r); inn, _ = loop(w - 2 * T, d - 2 * T, max(.002, r - T)); n = len(out); f = h if floor == 'high' else 0; e = 0 if floor == 'high' else h; s = 1 if floor == 'low' else -1
    ins = lambda P, k: [(x - k * (1 if x > 0 else -1), y - k * (1 if y > 0 else -1)) for x, y in P]; ring = lambda P, z: [bm.verts.new((x, y, z)) for x, y in P]
    rows = [(ring(ins(out, soft), f), f), (ring(ins(out, soft * .3), f + s * soft * .3), f + s * soft * .3), (ring(out, f + s * soft), f + s * soft), (ring(out, e), e), (ring(inn, e), e), (ring(inn, f + s * T), f + s * T)]
    for k, ((a, za), (b, zb)) in enumerate(zip(rows, rows[1:])):
        for i in range(n):
            j = (i + 1) % n; q = bm.faces.new((a[i], a[j], b[j], b[i]) if floor == 'high' else (b[i], b[j], a[j], a[i])); q.material_index = 0 if k < 3 else 1 if k == 3 else 2; q.smooth = k < 3
            for l in q.loops: v = l.vert; t = i if v in (a[i], b[i]) else j; u = U[t] + (1 if j == 0 and t == 0 else 0); l[uv].uv = (u, (v.co.z - 0) / h)
    top = bm.faces.new(rows[0][0] if floor == 'low' else rows[0][0][::-1]); top.material_index = 3 if len(mats) > 3 else 1; bm.faces.new(rows[-1][0][::-1] if floor == 'low' else rows[-1][0]).material_index = 2
    for l in top.loops: l[uv].uv = (l.vert.co.x / w + .5, l.vert.co.y / d + .5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return ob
def tray(name, mat, col):
    """A sheet of card with a hole in which the bowl sits up to its belly, and a pad under the foot."""
    zs = np.array([z for _, z in props.SEC]); rs = np.array([r for r, _ in props.SEC]); at = DECK - T - PAD; near = np.abs(zs - at) < .02; hole = float(rs[near].max()) + .012; me = bpy.data.meshes.new(name); ob = bpy.data.objects.new(name, me); col.objects.link(ob); me.materials.append(mat); bm = bmesh.new(); n = 128; hw, hd = W / 2 - T - .002, D / 2 - T - .002; c = -SHIFT[0]
    A, B = [], []
    for i in range(n): a = 2 * math.pi * i / n; x, y = math.cos(a), math.sin(a); k = min((hw - c * (1 if x > 0 else -1)) / max(abs(x), 1e-9), hd / max(abs(y), 1e-9)); A.append(bm.verts.new((c + hole * x, hole * y, DECK))); B.append(bm.verts.new((c + k * x, k * y, DECK)))
    for x, y in ((hw, hd), (-hw, hd), (-hw, -hd), (hw, -hd)): v = min(B, key=lambda q: (q.co.x - x) ** 2 + (q.co.y - y) ** 2); v.co.x, v.co.y = x, y
    for i in range(n): j = (i + 1) % n; bm.faces.new((A[i], B[i], B[j], A[j]))
    bm.to_mesh(me); bm.free(); s = ob.modifiers.new('board', 'SOLIDIFY'); s.thickness = .009; s.offset = -1; b = ob.modifiers.new('edge', 'BEVEL'); b.width = .0016; b.segments = 2; b.limit_method = 'ANGLE'
    bpy.ops.mesh.primitive_cylinder_add(radius=.165, depth=PAD, vertices=96, location=(c, 0, T + PAD / 2)); p = bpy.context.object; p.name = name + '_pad'; p.data.materials.append(mat); [q.objects.unlink(p) for q in p.users_collection]; col.objects.link(p); return ob, p
def card(name, image=None, colour='#EFE6D2', rough=.55):
    """Printed board: soft sheen of a dispersion varnish, a trace of fibre in the surface."""
    m = bpy.data.materials.new(name); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value = rough; b.inputs['Base Color'].default_value = lookdev.lin(colour); g = N.new('ShaderNodeTexNoise'); g.inputs['Scale'].default_value = 420; g.inputs['Detail'].default_value = 3; u = N.new('ShaderNodeBump'); u.inputs['Strength'].default_value = .10; u.inputs['Distance'].default_value = .0006; tc = N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'], g.inputs['Vector']); L.new(g.outputs[0], u.inputs['Height']); L.new(u.outputs[0], b.inputs['Normal'])
    if image: i = N.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(os.path.join(ART, image), check_existing=True); i.interpolation = 'Cubic'; L.new(i.outputs[0], b.inputs['Base Color'])
    return m
def make(scene):
    col = bpy.data.collections.new('Box'); scene.collection.children.link(col); core = card('BOX board', colour='#B9A98A', rough=.8); red = card('BOX inside', colour='#8E2D1A', rough=.7); amber = card('BOX lid inside', colour='#DE8E18', rough=.7)
    base = shell('box_base', W, D, H, 'low', [card('BOX wrap', 'wrap.png'), core, red], col); lid = shell('box_lid', LW, LD, LID, 'high', [card('BOX lid', 'lid.png'), core, amber, card('BOX top', 'top.png')], col); deck, pad = tray('box_tray', card('BOX tray', colour='#E4D7BC', rough=.8), col)
    for o in (lid, deck, pad): o.parent = base
    lid.location.z = H + T - LID + .0005; return dict(base=base, lid=lid, tray=deck, pad=pad)
# name: moment, direction to the camera, point looked at, height of the picture, pixels, place and turn of the box, how the lid lies, him: where, or None, ground
TIDE, AMBER, SHELL = '#0E2A28', '#DDA53C', '#E2D7BF'
JOBS = {
    'box-front': (None, (-.62, -1, .34), (0, 0, .50), 1.62, 1800, 1800, ((0, 0), 0), 'on', None, AMBER),
    'box-back': (None, (.60, 1, .30), (0, 0, .50), 1.62, 1800, 1800, ((0, 0), 0), 'on', None, AMBER),
    'box-both': ('Soak@90', (-.40, -1, .22), (-.07, 0, .50), 1.66, 2700, 1650, ((-.60, .30), 6), 'on', (.70, -.12, 0), AMBER),
    'box-open': ('Greet@36', (-.36, -1, .30), (.12, 0, .50), 1.82, 2400, 1650, ((-.62, .34), 4), 'leans', (.84, -.22, 0), AMBER),
    'box-inside': ('Soak@0', (-.30, -.52, 1.30), (.0, .0, .72), 1.42, 1800, 1800, ((0, 0), 0), 'off', 'in', AMBER),
    'box-fit': ('Soak@0', (0, -1, 0), (0, 0, .632), 1.28, 1600, 1600, ((0, 0), 0), 'on', 'in', SHELL),
}
def main():
    a = sys.argv[sys.argv.index('--') + 1:]; s = bpy.context.scene
    if a[1] == 'glb': return model(s, a[0])
    if a[1] == 'fit': import json; d = fit(); json.dump(d, open(a[0], 'w', newline='\n'), indent=1); print('FIT', d); assert min(d[k] for k in ('left', 'right', 'front', 'back', 'above')) > .3, 'he does not fit'; return
    out = a[0]; names = list(JOBS) if a[1] == 'all' else a[1].split(','); k = float(a[2]) if len(a) > 2 else 1.; n = int(a[3]) if len(a) > 3 else 160; os.makedirs(out, exist_ok=True); names = [x for x in names if not os.path.exists(os.path.join(out, x + '.png'))]; toy = pose.Toy(); box = make(s); E = lookdev.EDITIONS['soak']; piv, cam = lookdev.stage(s, AMBER); lookdev.engine(s, 'cycles', n); lookdev.assign(lookdev.materials(E)); his = [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]; home = toy.arm.location.copy()
    for name in names:
        when, d, t, h, w, hp, ((bx, by), turn), lid, him, gr = JOBS[name]; lookdev.ground(gr); [setattr(o, 'hide_render', him is None) for o in his]
        if when: c, f = when.split('@'); anim.assign(toy.arm, bpy.data.actions[c]); s.frame_set(int(f))
        b, L = box['base'], box['lid']; b.location = (bx, by, 0); b.rotation_euler = (0, 0, math.radians(turn)); inside = him == 'in'; [setattr(box[q], 'hide_render', not (inside or lid != 'on')) for q in ('tray', 'pad')]; L.hide_render = lid == 'off'
        L.location = (0, 0, H + T - LID + .0005); L.rotation_euler = (0, 0, 0)
        if lid == 'leans': tilt = math.radians(76); L.rotation_euler = (0, tilt, 0); L.location = (W / 2 + LID * math.cos(tilt) * 0 + .115, -.10, LW / 2 * math.sin(tilt) + .004)
        toy.arm.location = home + (Vector(SHIFT) if inside else Vector(him) if him else Vector()); toy.arm.update_tag(); bpy.context.view_layer.update(); cuts = section(s, box) if name == 'box-fit' else []
        d = Vector(d).normalized(); cd = cam.data; cd.type = 'ORTHO' if name == 'box-fit' else 'PERSP'; cd.ortho_scale = h; cd.sensor_fit, cd.sensor_height, cd.lens, cd.clip_start = 'VERTICAL', 24, 85, .02; cam.location = Vector(t) + d * (h * 85 / 24); cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); piv.rotation_euler[2] = math.atan2(d.x, -d.y)
        r = s.render; r.resolution_x, r.resolution_y, r.resolution_percentage = int(w * k), int(hp * k), 100; r.image_settings.file_format = 'PNG'; r.filepath = os.path.join(out, name + '.png'); t0 = time.time(); bpy.ops.render.render(write_still=True); print('PLATE', name, round(time.time() - t0, 1), 's'); [bpy.data.objects.remove(o) for o in cuts]; [b_.modifiers.remove(m) for b_ in box.values() for m in list(b_.modifiers) if m.type == 'BOOLEAN']
def section(s, box):
    """The near half of the box is taken away, he stays whole."""
    bpy.ops.mesh.primitive_cube_add(size=4, location=(0, -2., 0)); c = bpy.context.object; c.hide_render = True; c.data.materials.append(bpy.data.materials['BOX board'])
    for o in box.values(): m = o.modifiers.new('cut', 'BOOLEAN'); m.object = c; m.operation = 'DIFFERENCE'; m.solver = 'EXACT'; m.material_mode = 'TRANSFER' if hasattr(m, 'material_mode') else None
    return [c]
def fit():
    """Room left between him and the box on every side, in cm, from the resting pose of the exported model."""
    import types; sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'tests')); import glb_pose
    m = glb_pose.Model(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'exports/source/miso_raw.glb')); m.pose('Soak', 0); V = np.concatenate([m.mesh(p) for p in m.parts]) + SHIFT; lo, hi = V.min(0), V.max(0); cm = lambda x: round(float(x) * 18.1, 1)
    return dict(size=[cm(x) for x in hi - lo], outside=[cm(LW), cm(LD), cm(H + T + .0005)], inside=[cm(W - 2 * T), cm(D - 2 * T), cm(H - T)], left=cm(lo[0] + W / 2 - T), right=cm(W / 2 - T - hi[0]), front=cm(lo[1] + D / 2 - T), back=cm(D / 2 - T - hi[1]), above=cm(H - hi[2]))
def model(s, out):
    box = make(s); bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in box.values()]
    for m in bpy.data.materials:
        if m.name.startswith('BOX'): b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); [m.node_tree.links.remove(l) for l in list(b.inputs['Normal'].links)]
    bpy.ops.export_scene.gltf(filepath=out, use_selection=True, export_apply=True, export_animations=False, export_image_format='JPEG', export_image_quality=92); print('BOX', round(os.path.getsize(out) / 1024), 'KB')
if __name__ == '__main__': main()
