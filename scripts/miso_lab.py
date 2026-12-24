"""Sculpting bench: meshes chosen SDF parts straight from miso_geo and renders a clay sheet. Never touches the master.
blender -b --factory-startup --python scripts/miso_lab.py -- OUT.png PART[,PART..] [CELL] [VIEWS]
PART: a function in miso_geo, with :L or :R for sided parts, e.g. arm:L,foot:L,body"""
import bpy, sys, os, math, time, importlib.util
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import miso_geo as G
a = sys.argv[sys.argv.index('--') + 1:]
out, parts, cell = os.path.abspath(a[0]), a[1].split(','), float(a[2]) if len(a) > 2 else .0030
VIEWS = {'front': (0, -1, .05), 'outer': (1, -.12, .08), 'back': (0, 1, .05), 'inner': (-1, -.12, .08), 'top': (0, -.35, 1), 'below': (.05, -.35, -1),
         'tq': (.7, -.8, .35), 'tqb': (.7, .8, .35)}
names = a[3].split(',') if len(a) > 3 else ['front', 'outer', 'back', 'inner', 'top', 'below', 'tq', 'tqb']
BOX = {'arm': ((.09, -.20, .04), (.52, .12, .45)), 'foot': ((-.01, -.30, -.02), (.33, .18, .17)), 'sole': ((-.01, -.30, -.02), (.33, .18, .06)), 'body': ((-.32, -.29, .02), (.32, .29, .50)),
       'head': ((-.42, -.34, .38), (.42, .32, 1.09)), 'bowl': ((.19, -.28, .71), (.47, .01, .89)), 'bean': ((.23, -.25, .73), (.45, -.05, .94)),
       'lid': ((.04, -.34, .51), (.22, -.10, .70)), 'lowlid': ((.04, -.34, .51), (.22, -.10, .70)), 'collar': ((.13, -.28, .70), (.43, .05, .98)), 'pod': ((.18, -.12, .33), (.51, .13, .76)), 'calyx': ((.19, -.07, .57), (.44, .12, .76))}
s = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
clay = bpy.data.materials.new('clay')
b = next(n for n in clay.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
b.inputs['Base Color'].default_value = (.44, .42, .39, 1)
b.inputs['Roughness'].default_value = .5
t0, pts = time.time(), []
for p in parts:
    n, _, side = p.partition(':')
    if n == 'hoop':
        V, F = G.hoop_braid()[:2]
        me = bpy.data.meshes.new(p)
        me.from_pydata(V.tolist(), [], F.tolist())
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        me.materials.append(clay)
        s.collection.objects.link(bpy.data.objects.new(p, me))
        pts.append(V)
        continue
    fn = getattr(G, n)
    lo, hi = (np.array(v, float) for v in BOX[n])
    if side == 'R':
        lo, hi = np.array([-hi[0], lo[1], lo[2]]), np.array([-lo[0], hi[1], hi[2]])
    V, F, _ = G.mesh_sdf((lambda q, fn=fn, side=side: fn(q, side)) if side else fn, lo, hi, cell, 8)
    me = bpy.data.meshes.new(p)
    me.from_pydata(V.tolist(), [], F.tolist())
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.materials.append(clay)
    s.collection.objects.link(bpy.data.objects.new(p, me))
    pts.append(V)
    print('LAB', p, len(V), 'verts', 'size', (V.max(0) - V.min(0)).round(4).tolist())
P = np.vstack(pts)
mid, ext = Vector((P.max(0) + P.min(0)) / 2), float((P.max(0) - P.min(0)).max())
w = bpy.data.worlds.new('w')
s.world = w
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value, bg.inputs[1].default_value = (.62, .64, .66, 1), .35
piv = bpy.data.objects.new('piv', None)
s.collection.objects.link(piv)
for loc, e, size in (((-2.0, -2.4, 2.6), 130, 1.0), ((2.6, -1.2, .4), 16, 2.0), ((1.4, 2.4, 1.8), 80, .7)):
    d = bpy.data.lights.new('l', 'AREA')
    d.energy, d.size = e, size
    o = bpy.data.objects.new('l', d)
    s.collection.objects.link(o)
    o.location, o.parent = loc, piv
    o.rotation_euler = (-Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
piv.location = mid
cd = bpy.data.cameras.new('c')
c = bpy.data.objects.new('c', cd)
s.collection.objects.link(c)
s.camera = c
cd.type, cd.ortho_scale = 'ORTHO', ext * 1.12
s.render.engine = 'BLENDER_EEVEE'
s.eevee.taa_render_samples = 24
s.eevee.use_raytracing = True
s.render.resolution_x = s.render.resolution_y = 620
s.view_settings.view_transform = 'Khronos PBR Neutral'
tiles = []
for n in names:
    dv = Vector(VIEWS[n]).normalized()
    c.location = mid + dv * 4
    c.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler()
    piv.rotation_euler = (math.pi if n == 'below' else 0, 0, math.atan2(dv.x, -dv.y))
    s.render.filepath = f'{os.path.splitext(out)[0]}_{n}.png'
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(s.render.filepath)
    px = np.empty(620 * 620 * 4, np.float32)
    im.pixels.foreach_get(px)
    tiles.append(px.reshape(620, 620, 4))
    os.remove(s.render.filepath)
cols = 4
while len(tiles) % cols:
    tiles.append(np.ones((620, 620, 4), np.float32))
rows = [np.concatenate(tiles[i:i + cols], 1) for i in range(0, len(tiles), cols)]
sheet = np.concatenate(rows[::-1], 0)
img = bpy.data.images.new('sheet', sheet.shape[1], sheet.shape[0])
img.pixels.foreach_set(sheet.ravel())
img.filepath_raw, img.file_format = out, 'PNG'
img.save()
print('LAB done', names, round(time.time() - t0, 1), 's')
