"""Breakdown pictures for the page about his making, taken from the scene as it is today: finished and clay from the camera of making.py, one lamp at a time, skin weights as colours, and the cut of the skin.
blender -b scripts/blend/miso_v3.blend --python scripts/build/breakdown.py -- OUT [size] [samples]        What is there already is not rendered again."""
import sys, os, time, json, colorsys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy, numpy as np
import pose, lookdev, closeup, battery
a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; size = int(a[1]) if len(a) > 1 else 1440; n = int(a[2]) if len(a) > 2 else 96; s = bpy.context.scene; G = '#E2D7BF'; NIGHT = '#0E2A28'; os.makedirs(out, exist_ok=True)
def shoot(name, px=size):
    f = os.path.join(out, name + '.png')
    if os.path.exists(f): return
    s.render.resolution_x = s.render.resolution_y = px; t0 = time.time(); s.render.filepath = f; bpy.ops.render.render(write_still=True); print('MADE', name, round(time.time() - t0, 1), 's')
toy = pose.Toy(); battery.strike(toy, 'settled'); piv, cam = lookdev.stage(s, G); lookdev.engine(s, 'cycles', n); s.render.image_settings.file_format = 'PNG'; battery.frame(cam, piv, (-.42, -.90, .26), (.045, 0, .475), 1.14)
# the cut of the skin, as polygons of the cage
skin = bpy.data.objects['skin']; me = skin.data; uv = me.uv_layers.active.data; cut = [[[round(uv[i].uv[0], 4), round(uv[i].uv[1], 4)] for i in p.loop_indices] for p in me.polygons]
json.dump(cut, open(os.path.join(out, 'cut.json'), 'w'), separators=(',', ':')); print('CUT', len(cut), 'faces', sum(len(p) == 4 for p in cut), 'quads')
lookdev.assign(lookdev.materials(lookdev.EDITIONS['soak'])); shoot('break-finished')
# the lamps, one after the other, on his own ground
lookdev.ground(NIGHT) if hasattr(lookdev, 'ground') else None; lamps = {o.name: o for o in bpy.data.objects if o.type == 'LIGHT'}; bg = next(x for x in s.world.node_tree.nodes if x.type == 'BACKGROUND'); air = bg.inputs[1].default_value
for name, on in (('light-key', ('key',)), ('light-rim', ('rim',)), ('light-fill', ('fill', 'top', 'strip', 'wall')), ('light-all', tuple(lamps))):
    for k, o in lamps.items(): o.hide_render = k not in on
    bg.inputs[1].default_value = air if name in ('light-all', 'light-fill') else 0; shoot(name, 1000)
for o in lamps.values(): o.hide_render = False
bg.inputs[1].default_value = air; lookdev.ground(G) if hasattr(lookdev, 'ground') else None
# clay, then every bone in a colour of its own, mixed where bones share the skin
closeup.dress('clay'); lookdev.stage_floor(G); shoot('break-clay')
names = {g.index: g.name for g in skin.vertex_groups if g.name.startswith('DEF_')}; order = sorted(names.values()); hue = {b: np.array(colorsys.hsv_to_rgb((i * .381966) % 1, .78, .82)) ** 2.2 for i, b in enumerate(order)}; C = np.zeros((len(me.vertices), 4), np.float32); C[:, 3] = 1
for v in me.vertices:
    w = [(names[g.group], g.weight) for g in v.groups if g.group in names]; t = sum(x for _, x in w) or 1; C[v.index, :3] = sum((hue[b] * (x / t) for b, x in w), np.zeros(3))
at = me.attributes.new('bones', 'FLOAT_COLOR', 'POINT'); at.data.foreach_set('color', C.ravel()); m = bpy.data.materials.new('shares'); m.use_nodes = True; nt = m.node_tree; p = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); q = nt.nodes.new('ShaderNodeAttribute'); q.attribute_name = 'bones'; nt.links.new(q.outputs['Color'], p.inputs['Base Color']); p.inputs['Roughness'].default_value = .55; me.materials.clear(); me.materials.append(m); print('BONES in the skin', len(order)); shoot('break-weights')
