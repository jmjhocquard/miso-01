"""Two pictures for the page and the documents: the clay model with its polygon lines, and the skeleton inside a clear body.
blender -b scripts/blend/miso_v3.blend --python scripts/build/making.py -- OUT [size] [samples]"""
import sys, os, time, math
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix
import pose, lookdev, closeup, battery
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; size = int(a[1]) if len(a) > 1 else 1440; n = int(a[2]) if len(a) > 2 else 64; s = bpy.context.scene; G = '#E2D7BF'; os.makedirs(out, exist_ok=True)
def shoot(name): t0 = time.time(); s.render.filepath = os.path.join(out, name + '.png'); bpy.ops.render.render(write_still=True); print('MADE', name, round(time.time() - t0, 1), 's')
toy = pose.Toy(); battery.strike(toy, 'settled'); piv, cam = lookdev.stage(s, G); lookdev.engine(s, 'cycles', n); r = s.render; r.resolution_x = r.resolution_y = size; r.image_settings.file_format = 'PNG'; battery.frame(cam, piv, (-.42, -.90, .26), (.045, 0, .475), 1.14)
# skeleton: every bone that carries skin is a slim red spindle, every helper a small dark bead
def spindle(bm, p, q, w):
    d = q - p; L = d.length
    if L < 1e-4: return
    m = Matrix.Translation(p) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4(); w = min(w, L * .30); at = min(w * 1.2, L * .3); V = [bm.verts.new(m @ Vector(v)) for v in ((0, 0, 0), (w, 0, at), (0, w, at), (-w, 0, at), (0, -w, at), (0, 0, L))]
    for i in range(4): bm.faces.new((V[0], V[1 + (i + 1) % 4], V[1 + i])); bm.faces.new((V[5], V[1 + i], V[1 + (i + 1) % 4]))
carry, help_ = bmesh.new(), bmesh.new(); W = toy.arm.matrix_world
for b in toy.P:
    p, q = W @ b.head, W @ b.tail
    if b.name.startswith('DEF_'): spindle(carry, p, q, .0085)
    elif b.name[:4] in ('MCH_', 'ORG_') and math.hypot(p[0], p[1]) < .42: bmesh.ops.create_icosphere(help_, subdivisions=2, radius=.0034, matrix=Matrix.Translation(p))
def put(bm, name, col, rough): me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); s.collection.objects.link(o); me.materials.append(closeup.flat(name, col, rough)); o.hide_render = True; return o
bones = [put(carry, 'WGT_carry', (.62, .045, .012), .4), put(help_, 'WGT_help', (.02, .035, .035), .5)]
# cage: the polygons he is made of, before subdivision
keep = set(bpy.data.objects); closeup.dress('wire'); lookdev.stage_floor(G); shoot('making-cage'); wires = [o for o in bpy.data.objects if o not in keep]
for o in wires: o.hide_render = True
for o in bpy.data.objects:
    for m in o.modifiers:
        if m.type == 'SUBSURF': m.show_render = True
g = bpy.data.materials.new('clear'); nt = g.node_tree if g.node_tree else (setattr(g, 'use_nodes', True) or g.node_tree); N = nt.nodes; [N.remove(x) for x in list(N)]; o = N.new('ShaderNodeOutputMaterial'); mix = N.new('ShaderNodeMixShader'); clear = N.new('ShaderNodeBsdfTransparent'); body = N.new('ShaderNodeBsdfPrincipled'); lw = N.new('ShaderNodeLayerWeight'); ramp = N.new('ShaderNodeMapRange')
body.inputs['Base Color'].default_value = (.60, .56, .50, 1); body.inputs['Roughness'].default_value = .45; lw.inputs[0].default_value = .35; ramp.inputs['To Min'].default_value = .10; ramp.inputs['To Max'].default_value = .80; L = nt.links; L.new(lw.outputs['Facing'], ramp.inputs['Value']); L.new(ramp.outputs[0], mix.inputs[0]); L.new(clear.outputs[0], mix.inputs[1]); L.new(body.outputs[0], mix.inputs[2]); L.new(mix.outputs[0], o.inputs['Surface'])
for x in keep:
    if x.type == 'MESH' and not x.name.startswith('WGT') and x.name != 'sweep' and x.data.materials: [x.data.materials.__setitem__(i, g) for i in range(len(x.data.materials))]
for x in bones: x.hide_render = False
s.cycles.transparent_max_bounces = 24; shoot('making-bones')
