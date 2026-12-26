"""MISO v4, materials, light and camera for Blender. Every material is a node graph; colours that change with an edition sit in named RGB nodes."""
import os, sys, math, json
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy, numpy as np
from mathutils import Vector
TEX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'textures')
def lin(h): return tuple(((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))) + (1,)
class Graph:
    def __init__(g, name): m = bpy.data.materials.get(name); m and bpy.data.materials.remove(m); g.m = bpy.data.materials.new(name); g.t = g.m.node_tree; g.b = next(n for n in g.t.nodes if n.type == 'BSDF_PRINCIPLED'); g.last = None
    def node(g, kind, **k): n = g.t.nodes.new('ShaderNode' + kind); [setattr(n, a, v) for a, v in k.items()]; return n
    def put(g, sock, v): g.t.links.new(v, sock) if hasattr(v, 'links') else setattr(sock, 'default_value', v)
    def math(g, op, *a, clamp=False): n = g.node('Math', operation=op, use_clamp=clamp); [g.put(n.inputs[i], v) for i, v in enumerate(a)]; return n.outputs[0]
    def map(g, v, a, b, c=0., d=1.): n = g.node('MapRange', interpolation_type='SMOOTHSTEP'); g.put(n.inputs[0], v); [g.put(n.inputs[i + 1], x) for i, x in enumerate((a, b, c, d))]; return n.outputs[0]
    def mix(g, f, a, b, blend='MIX'): n = g.node('Mix', data_type='RGBA', blend_type=blend); g.put(n.inputs[0], f); g.put(n.inputs[6], a); g.put(n.inputs[7], b); return n.outputs[2]
    def grey(g, f, a, b): return g.math('ADD', a, g.math('MULTIPLY', f, b - a)) if not hasattr(f, '__float__') else a + (b - a) * f
    def attr(g, name, out='Fac'): return g.node('Attribute', attribute_name=name).outputs[out]
    def rest(g): return g.attr('rest', 'Vector')
    def noise(g, scale, detail=3., rough=.5, vec=None): n = g.node('TexNoise'); g.put(n.inputs['Scale'], scale); g.put(n.inputs['Detail'], detail); g.put(n.inputs['Roughness'], rough); g.put(n.inputs['Vector'], vec if vec is not None else g.rest()); return n.outputs[0]
    def image(g, path, uv=None, colour=False, clip='EXTEND'):
        n = g.node('TexImage', interpolation='Cubic', extension=clip); n.image = bpy.data.images.load(path, check_existing=True); n.image.colorspace_settings.name = 'sRGB' if colour else 'Non-Color'
        if uv: u = g.node('UVMap', uv_map=uv); g.put(n.inputs[0], u.outputs[0])
        s = g.node('SeparateColor'); g.put(s.inputs[0], n.outputs[0]); return s.outputs[0], s.outputs[1], s.outputs[2], n.outputs[0]
    def bump(g, height, dist, strength=1.):
        n = g.node('Bump'); g.put(n.inputs['Height'], height); n.inputs['Distance'].default_value = dist; n.inputs['Strength'].default_value = strength; g.last is not None and g.t.links.new(g.last, n.inputs['Normal']); g.last = n.outputs[0]
    def out(g, **k):
        names = dict(base='Base Color', rough='Roughness', coat='Coat Weight', coat_rough='Coat Roughness', sss='Subsurface Weight', sss_scale='Subsurface Scale', sheen='Sheen Weight', trans='Transmission Weight', ior='IOR', spec='Specular IOR Level', emit='Emission Color', glow='Emission Strength', metal='Metallic')
        for a, v in k.items(): setattr(g.b.inputs['Subsurface Radius'], 'default_value', v) if a == 'sss_radius' else g.put(g.b.inputs[names[a]], v)
        if g.last is not None: g.t.links.new(g.last, g.b.inputs['Normal'])
        return g.m
def pictures(g, folder, name, normal=1.):
    """Colour, shading and normals of a painted part."""
    base = g.image(os.path.join(folder, name + '_base.png'), 'UV', True)[3]; sky, rough, extra, _ = g.image(os.path.join(folder, name + '_orm.png'), 'UV'); n = g.node('NormalMap', uv_map='UV'); g.put(n.inputs['Color'], g.image(os.path.join(folder, name + '_nrm.png'), 'UV')[3]); n.inputs['Strength'].default_value = normal; g.last = n.outputs[0]; return base, sky, rough, extra
def materials(ed, broth):
    """ed: one entry of editions.json, broth: one of broths.json. Every ingredient has its own material: a new broth changes nothing but the broth."""
    M = {}; g = Graph('MISO skin'); base, sky, rough, red = pictures(g, TEX, 'skin'); g.out(base=base, rough=rough, sss=g.math('SUBTRACT', .16, g.math('MULTIPLY', red, .08)), sss_scale=.022, sss_radius=(1., .45, .22), coat=g.math('MULTIPLY', red, .50), coat_rough=.12); M['skin'] = g.m
    # Lids are half a millimetre thin: light under their skin would let the glint of the eye shine through a closed one.
    def plain(name, **k): h = Graph(name); h.out(base=h.attr('Col', 'Color'), **k); return h.m
    M['face'] = plain('MISO lids', rough=.56); M['eyes'] = plain('MISO eyes', rough=.14, coat=.9, coat_rough=.02); h = Graph('MISO glint'); h.out(base=(1, .98, .94, 1), rough=.4, emit=(1, .98, .94, 1), glow=1.3); M['glint'] = h.m
    M['bean'] = plain('MISO bean', rough=.38, coat=.20, coat_rough=.25, sss=.16, sss_scale=.014, sss_radius=(1., .7, .35)); M['food'] = plain('MISO food', rough=.42, coat=.35, coat_rough=.10, sss=.20, sss_scale=.012, sss_radius=(1., .85, .5))
    g = Graph('MISO ladle'); P = g.rest(); s = g.node('SeparateXYZ'); g.put(s.inputs[0], P); v = g.node('CombineXYZ'); g.put(v.inputs[0], g.math('MULTIPLY', s.outputs[0], .35)); g.put(v.inputs[1], s.outputs[1]); g.put(v.inputs[2], g.math('MULTIPLY', s.outputs[2], 1.6)); n = g.noise(55., 3., .55, v.outputs[0]); g.bump(n, .0004, .35); g.out(base=g.mix(g.math('MULTIPLY', g.map(n, .42, .66), .30), g.attr('Col', 'Color'), lin('#8E4A1B')), rough=.34, coat=.6, coat_rough=.10); M['ladle'] = g.m
    M['bowl'] = bowl(ed); g = Graph('MISO broth'); P = g.rest(); a, b = g.noise(7.5, 4., .62, P), g.noise(24., 3., .6, P); cl = g.math('ADD', g.math('MULTIPLY', a, .7), g.math('MULTIPLY', b, .3)); g.out(base=g.mix(g.map(cl, .40, .62), lin(broth['deep']), lin(broth['cloud'])), rough=.07, ior=1.34, coat=.3, coat_rough=.02, sss=.25, sss_scale=.04, sss_radius=(1., .6, .25)); M['broth'] = g.m
    return M
def bowl(ed): g = Graph('MISO bowl'); base, sky, rough, metal = pictures(g, os.path.join(TEX, 'bowls'), ed['id']); return g.out(base=base, rough=rough, metal=metal, coat=ed.get('coat', .6) * .6, coat_rough=.08, ior=1.52)
def paper(colour): g = Graph('MISO ground'); n = g.noise(1.4, 3., .5, g.node('TexCoord').outputs['Object']); g.bump(g.noise(240., 2., .6, g.node('TexCoord').outputs['Object']), .0006, .22); return g.out(base=g.mix(g.math('MULTIPLY', n, .10), lin(colour), (0, 0, 0, 1)), rough=.85, spec=.15)
def stage(s, ground, warm=1.):
    """Seamless ground, a large warm key from the front left, a cool narrow rim from behind right, a soft fill, one long strip for the glaze."""
    col = bpy.data.collections.new('Stage'); s.collection.children.link(col); n = 96; R = (0., 3., 6., 12., 40.); V = [(0, 0, 0)] + [(r * math.cos(2 * math.pi * k / n), r * math.sin(2 * math.pi * k / n), 0) for r in R[1:] for k in range(n)]; F = [(0, 1 + k, 1 + (k + 1) % n) for k in range(n)] + [(1 + j * n + k, 1 + (j + 1) * n + k, 1 + (j + 1) * n + (k + 1) % n, 1 + j * n + (k + 1) % n) for j in range(len(R) - 2) for k in range(n)]; me = bpy.data.meshes.new('sweep'); me.from_pydata(V, [], F); me.shade_smooth(); fl = bpy.data.objects.new('sweep', me); col.objects.link(fl); me.materials.append(paper(ground))
    def area(n, loc, aim, size, power, colour, sy=None): l = bpy.data.lights.new(n, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size, sy or size; l.energy = power; l.color = colour; o = bpy.data.objects.new(n, l); col.objects.link(o); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
    area('key', (-1.9, -2.0, 2.2), (0, 0, .40), 1.7, 74 * warm, (1, .90, .78)); area('rim', (1.7, 1.7, 1.6), (.05, 0, .5), .35, 40, (.86, .93, 1), 1.6); area('fill', (2.2, -1.9, .7), (0, 0, .35), 2.0, 19, (1, .90, .80)); area('top', (.1, .4, 2.8), (0, 0, .3), 1.4, 16, (1, .96, .9)).visible_glossy = False; area('strip', (-.5, -2.6, .16), (0, 0, .18), .12, 5, (1, .95, .88), 1.5).rotation_euler.rotate_axis('Z', math.pi / 2)
    w = s.world or bpy.data.worlds.new('w'); s.world = w; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = lin(ground); bg.inputs[1].default_value = .50; cd = bpy.data.cameras.new('camera'); cd.lens = 85; cam = bpy.data.objects.new('camera', cd); col.objects.link(cam); s.camera = cam; s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.look = 'None'; return cam
def engine(s, name='eevee', samples=48):
    if name == 'cycles':
        p = bpy.context.preferences.addons['cycles'].preferences; p.compute_device_type = 'HIP'; p.get_devices(); [setattr(d, 'use', d.type == 'HIP') for d in p.devices]; s.render.engine = 'CYCLES'; s.cycles.device = 'GPU' if any(d.use for d in p.devices) else 'CPU'; s.cycles.samples = samples; s.cycles.use_adaptive_sampling = True; s.cycles.use_denoising = True; s.cycles.denoiser = 'OPENIMAGEDENOISE'; s.cycles.max_bounces = 8
    else: s.render.engine = 'BLENDER_EEVEE'; s.eevee.taa_render_samples = samples; s.eevee.use_raytracing = True
def aim(cam, at=(0, 0, .42), turn=16, lift=9, size=1.25, res=(900, 900), shift=(0, 0)):
    """size: how much of the world the shorter side of the picture shows."""
    s = bpy.context.scene; s.render.resolution_x, s.render.resolution_y = res; cam.data.sensor_fit = 'HORIZONTAL'; f = cam.data.lens / cam.data.sensor_width; d = size * f * max(1., res[0] / res[1]); t, l = math.radians(turn), math.radians(lift); p = Vector(at); cam.location = p + Vector((math.sin(t) * math.cos(l), -math.cos(t) * math.cos(l), math.sin(l))) * d; cam.rotation_euler = (p - cam.location).to_track_quat('-Z', 'Y').to_euler(); cam.data.shift_x, cam.data.shift_y = shift
def shot(path): s = bpy.context.scene; s.render.filepath = path; bpy.ops.render.render(write_still=True)
