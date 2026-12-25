"""Materials, light and cameras of MISO v3. Materials are node graphs (the master); textures.py bakes them for the web.
Preview: blender -b scripts/blend/wip.blend --python scripts/build/lookdev.py -- OUTDIR pose:view[,pose:view] - size engine samples [ground]"""
import sys, os, math, json
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy
from mathutils import Vector
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); TEX = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'textures')
def lin(h): return tuple(((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))) + (1,)
EDITIONS = {k: {a: b for a, b in v.items() if b[:1] == '#'} for k, v in json.load(open(os.path.join(ROOT, 'web', 'src', 'data', 'editions.json'), encoding='utf8')).items()}; EDITIONS['soak'] = EDITIONS['red-miso']          # one list of colours for Blender and the site
GROUNDS = dict(ink='#2E3D3A', sage='#59604F', brown='#3B2A20', clay='#8A4B32', stone='#77726A', night='#23272A')
class Graph:
    """Small helper: numbers, colours and sockets can be mixed freely."""
    def __init__(g, mat): g.t = mat.node_tree; g.b = next(n for n in g.t.nodes if n.type == 'BSDF_PRINCIPLED')
    def node(g, kind, **k): n = g.t.nodes.new('ShaderNode' + kind); [setattr(n, a, v) for a, v in k.items()]; return n
    def put(g, sock, v):
        if hasattr(v, 'links'): g.t.links.new(v, sock)
        else: sock.default_value = v
    def math(g, op, *a, clamp=False):
        n = g.node('Math', operation=op, use_clamp=clamp); [g.put(n.inputs[i], v) for i, v in enumerate(a)]; return n.outputs[0]
    def map(g, v, a, b, c=0., d=1., smooth=True):
        n = g.node('MapRange', interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR'); g.put(n.inputs[0], v); [g.put(n.inputs[i + 1], x) for i, x in enumerate((a, b, c, d))]; return n.outputs[0]
    def mix(g, f, a, b, blend='MIX'):
        n = g.node('Mix', data_type='RGBA', blend_type=blend); g.put(n.inputs[0], f); g.put(n.inputs[6], a); g.put(n.inputs[7], b); return n.outputs[2]
    def attr(g, name): return g.node('Attribute', attribute_name=name).outputs['Fac']
    def coord(g, kind='Object', scale=(1, 1, 1)):
        c = g.node('Attribute', attribute_name='rest').outputs['Vector'] if kind == 'Rest' else g.node('TexCoord').outputs[kind]; m = g.node('Mapping'); g.put(m.inputs['Vector'], c); m.inputs['Scale'].default_value = scale; return m.outputs[0]
    def noise(g, scale, detail=3., rough=.5, vec=None, dist=0.):
        n = g.node('TexNoise'); g.put(n.inputs['Scale'], scale); g.put(n.inputs['Detail'], detail); g.put(n.inputs['Roughness'], rough); g.put(n.inputs['Distortion'], dist)
        if vec is not None: g.put(n.inputs['Vector'], vec)
        return n.outputs[0]
    def image(g, name):
        n = g.node('TexImage', interpolation='Cubic'); p = os.path.join(TEX, name)
        if os.path.exists(p): n.image = bpy.data.images.load(p, check_existing=True); n.image.colorspace_settings.name = 'Non-Color'
        return n.outputs[0]
    def bump(g, height, dist, strength=1.):
        n = g.node('Bump'); g.put(n.inputs['Height'], height); n.inputs['Distance'].default_value = dist; n.inputs['Strength'].default_value = strength; last = getattr(g, 'last', None); last is not None and g.t.links.new(last, n.inputs['Normal']); g.last = n.outputs[0]
    def out(g, **k):
        names = dict(base='Base Color', rough='Roughness', coat='Coat Weight', coat_rough='Coat Roughness', sss='Subsurface Weight', sss_scale='Subsurface Scale', sheen='Sheen Weight', sheen_rough='Sheen Roughness', trans='Transmission Weight', ior='IOR', spec='Specular IOR Level')
        for a, v in k.items():
            if a == 'sss_radius': g.b.inputs['Subsurface Radius'].default_value = v
            elif a == 'sheen_tint': g.b.inputs['Sheen Tint'].default_value = v
            else: g.put(g.b.inputs[names[a]], v)
        if getattr(g, 'last', None) is not None: g.t.links.new(g.last, g.b.inputs['Normal'])
def new(name):
    m = bpy.data.materials.get(name)
    if m: bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name); return m, Graph(m)
def materials(E):
    C = {k: lin(v) for k, v in E.items()}; M = {}
    # skin: unglazed porcelain, satin; the red is a dipped glaze with a bead at its edge
    m, g = new('MISO skin'); M['skin'] = m; s = g.attr('s_line'); d = g.math('MULTIPLY', g.math('SUBTRACT', g.image('skin_mark.png'), .5), .064); red = g.map(d, -.0005, .0005); rest = g.coord('Rest'); big = g.noise(5., 3., .55, rest); fine = g.noise(230., 2., .6, rest)
    ang = g.math('ARCTAN2', g.attr('ax'), g.attr('ay')); fib = g.node('CombineXYZ'); g.put(fib.inputs[0], g.math('MULTIPLY', ang, 9.)); g.put(fib.inputs[1], g.math('MULTIPLY', s, 2.2)); fibre = g.noise(5.5, 4., .62, fib.outputs[0]); top = g.map(s, .50, .74)
    warm = g.math('ADD', g.math('MULTIPLY', g.map(big, .42, .72), .16), g.math('MULTIPLY', g.math('MULTIPLY', top, g.map(fibre, .38, .66)), .55), clamp=True); height = g.node('SeparateXYZ'); g.put(height.inputs[0], g.node('Attribute', attribute_name='rest').outputs['Vector']); tide = g.math('MULTIPLY', g.map(g.math('ADD', height.outputs[2], g.math('MULTIPLY', big, .006)), .268, .258), g.map(g.attr('arm_s'), .0, .060, 1., 0.)); base = g.mix(warm, C['body'], C['warm']); base = g.mix(g.math('MULTIPLY', tide, .16), base, C['broth'])
    thin = g.map(d, .0002, .0042, .75, 0.); glaze = g.mix(thin, C['mark'], C['mark_thin']); glaze = g.mix(g.math('MULTIPLY', g.map(fibre, .45, .75), .22), glaze, C['lacquer']); base = g.mix(red, base, glaze); base = g.mix(g.map(g.attr('edge_ink'), .35, .75), base, C['ink']); base = g.mix(g.attr('mouth'), base, C['mouth'])
    g.bump(g.math('ADD', fine, g.math('MULTIPLY', g.math('MULTIPLY', fibre, top), 2.2)), .00022, .55); g.bump(g.math('ADD', g.map(d, -.0012, .0010), g.math('MULTIPLY', g.map(g.math('ABSOLUTE', g.math('SUBTRACT', d, .0016)), .0022, 0.), .55)), .0011, .8)
    g.out(base=base, rough=g.math('SUBTRACT', g.math('ADD', g.mix(red, (.52,) * 3 + (1,), (.35,) * 3 + (1,)), g.math('MULTIPLY', g.math('SUBTRACT', big, .5), .10)), g.math('MULTIPLY', tide, .26)), sss=.12, sss_scale=.02, sss_radius=(1., .45, .22), coat=g.math('MULTIPLY', red, .30), coat_rough=.22)
    # bowl: thrown stoneware. One idea rules it: the thickness of the glaze. Thin on the lip (brown line), even on the wall, dark where it pools at the hip, and it stops above a bare foot
    def glazed(name, over, inside, clay, rough, k):
        m, g = new(name); o = g.coord('Rest'); sep = g.node('SeparateXYZ'); g.put(sep.inputs[0], g.node('Attribute', attribute_name='local').outputs['Vector']); x, y, z = sep.outputs; n = g.noise(26. / k, 3., .55, o); slow = g.noise(7. / k, 2., .5, o); inn = g.attr('inside'); wob = lambda a: g.math('ADD', z, g.math('MULTIPLY', g.math('SUBTRACT', n, .5), a))
        lip = g.map(wob(.0030), .2925, .2975); bare = g.math('MAXIMUM', g.attr('bare'), g.map(wob(.0050), .0352, .0338)); pool = g.math('MULTIPLY', g.math('MAXIMUM', g.map(z, .1150, .0520), g.map(g.math('ABSOLUTE', g.math('SUBTRACT', wob(.0050), .0375)), .0042, .0015)), g.math('SUBTRACT', 1., inn))
        base = g.mix(inn, over, inside); base = g.mix(g.math('MULTIPLY', pool, .62), base, (.30, .26, .26, 1), 'MULTIPLY'); base = g.mix(g.math('MULTIPLY', g.map(g.noise(95. / k, 2., .5, o), .60, .72), .13), base, clay); base = g.mix(g.math('MAXIMUM', g.math('MULTIPLY', lip, .80), bare), base, clay)
        coat = g.math('MULTIPLY', g.math('SUBTRACT', 1., bare), g.math('SUBTRACT', 1., g.math('MULTIPLY', lip, .55))); rings = g.math('SINE', g.math('ADD', g.math('MULTIPLY', z, 214.), g.math('MULTIPLY', slow, 3.2))); g.bump(g.math('MULTIPLY', rings, g.math('MULTIPLY', g.map(z, .285, .20), g.map(z, .050, .085))), .00055 * k, .7); g.bump(slow, .0012 * k, .16); g.bump(g.math('MULTIPLY', g.noise(520. / k, 2., .7, o), bare), .0006 * k, .7)      # rings of the potter's fingers, a long wave in the glaze, sand in the bare clay
        return m, g, base, coat, g.mix(bare, (rough,) * 3 + (1,), (.82,) * 3 + (1,)), x, y, z, inn
    m, g, base, coat, ro, x, y, z, inn = glazed('MISO bowl', C['lacquer'], C['inside'], C['clay'], .40, 1.); M['bowl'] = m
    c = g.node('CombineXYZ'); g.put(c.inputs[0], g.math('ADD', g.math('MULTIPLY', g.math('ARCTAN2', g.math('MULTIPLY', x, -1.), y), .262 / .16), .5)); g.put(c.inputs[1], g.math('ADD', g.math('MULTIPLY', g.math('SUBTRACT', z, .158), 1 / .16), .5)); im = g.image('seal.png'); g.put(im.node.inputs[0], c.outputs[0]); im.node.extension = 'EXTEND'; back = g.math('MULTIPLY', g.map(y, .05, .10), g.math('SUBTRACT', 1., inn)); d = g.math('MULTIPLY', g.math('SUBTRACT', im, .5), .02); g.bump(g.math('MULTIPLY', g.math('MULTIPLY', g.map(d, -.0006, .0010), back), -1.), .0024, .9); base = g.mix(g.math('MULTIPLY', g.map(d, .0002, .0016), g.math('MULTIPLY', back, .70)), base, (.30, .26, .26, 1), 'MULTIPLY')      # the seal is pressed into the wet clay: the glaze pools in it
    g.out(base=base, rough=ro, coat=coat, coat_rough=.10, ior=1.52, spec=.42)
    m, g, base, coat, ro, *_ = glazed('MISO ladle', C['amber'], C['amber'], C['clay'], .38, .33); M['ladle'] = m; g.out(base=base, rough=ro, coat=coat, coat_rough=.10, ior=1.52, spec=.42); m2 = m.copy(); m2.name = 'MISO handle'; M['stub'] = m2
    # broth: nearly clear, the colour hangs in it as a cloud. Read at three depths along the bent line of sight, so it slides under the surface when the camera moves
    m, g = new('MISO broth'); M['broth'] = m; geo = g.node('NewGeometry'); inc = g.node('VectorTransform', vector_type='VECTOR', convert_from='WORLD', convert_to='OBJECT'); g.put(inc.inputs[0], geo.outputs['Incoming']); rest = g.node('Attribute', attribute_name='rest').outputs['Vector']; cl = None
    for depth, w in ((.016, .30), (.044, .40), (.083, .30)):
        v = g.node('VectorMath', operation='SCALE'); g.put(v.inputs[0], inc.outputs[0]); g.put(v.inputs['Scale'], -depth / 1.34); a = g.node('VectorMath', operation='ADD'); g.put(a.inputs[0], rest); g.put(a.inputs[1], v.outputs[0]); f = g.node('VectorMath', operation='MULTIPLY_ADD'); g.put(f.inputs[0], a.outputs[0]); f.inputs[1].default_value = (1, 1, 0); f.inputs[2].default_value = (0, 0, depth * 9); t = g.node('TexNoise', noise_dimensions='4D'); g.put(t.inputs['Vector'], f.outputs[0]); g.put(t.inputs['Scale'], 15. - 60 * depth); g.put(t.inputs['Detail'], 6.); g.put(t.inputs['Roughness'], .62); g.put(t.inputs['Distortion'], .8); t.inputs['W'].driver_add('default_value').driver.expression = 'frame*.0035'; part = g.math('MULTIPLY', g.map(t.outputs[0], .40, .62), w); cl = part if cl is None else g.math('ADD', cl, part)
    clear = g.math('MULTIPLY', g.map(g.attr('dw'), .008, .040), g.map(g.attr('db'), .004, .024)); cl = g.math('MULTIPLY', cl, g.math('ADD', .10, g.math('MULTIPLY', clear, .90))); deep = g.map(g.attr('dw'), 0., .030); under = g.mix(deep, C['inside'], C['broth']); under = g.mix(.42, under, C['broth'], 'MULTIPLY'); g.out(base=g.mix(cl, under, C['cloud']), rough=.045, coat=0., ior=1.34, spec=.40)
    m, g = new('MISO drops'); M['drops'] = m; g.out(base=g.mix(.35, C['broth'], C['cloud']), rough=.05, ior=1.34)
    m, g = new('MISO garnish'); M['garnish'] = m; o = g.coord('Rest'); green, dark = g.attr('green'), g.attr('dark'); kind = g.map(g.attr('piece_kind'), .25, .75); n = g.noise(60., 4., .6, o); f = g.noise(260., 3., .6, o); leek = g.mix(g.map(green, .45, .92), C['leek_in'], C['leek']); base = g.mix(g.math('MULTIPLY', g.map(n, .4, .8), .10), C['tofu'], C['cloud']); base = g.mix(kind, base, leek); base = g.mix(dark, base, C['wakame']); 
    g.bump(f, .0005, .45); g.out(base=base, rough=g.mix(dark, (.42,) * 3 + (1,), (.24,) * 3 + (1,)), coat=.25, coat_rough=.12, sss=.18, sss_scale=.012, sss_radius=(1., .8, .5))
    m, g = new('MISO cord'); M['lash'] = m; o = g.coord('Rest', (1, 1, 1)); n = g.noise(420., 3., .7, o); g.bump(n, .0011, .9); g.out(base=g.mix(g.map(n, .3, .7), C['cord'], C['warm']), rough=.92, sheen=.25, sheen_rough=.6)
    m, g = new('MISO pod'); M['pod'] = m; o = g.coord('Rest'); n = g.noise(38., 4., .6, o); f = g.noise(520., 2., .7, o); g.bump(f, .0007, .6); g.bump(n, .0016, .35); g.out(base=g.mix(g.map(n, .35, .75), C['pod'], C['pod_warm']), rough=.72, sheen=.55, sheen_rough=.35, sheen_tint=lin('#DDE3B0'), sss=.10, sss_scale=.02, sss_radius=(.5, 1., .2))
    m, g = new('MISO bean'); M['bean'] = m; o = g.coord('Rest'); n = g.noise(34., 3., .5, o); g.bump(g.noise(120., 3., .6, o), .0005, .35); g.out(base=g.mix(g.map(g.attr('hilum'), .30, .62), g.mix(g.map(n, .4, .8), C['soy'], C['warm']), C['hilum']), rough=.38, coat=.15, coat_rough=.3, sss=.15, sss_scale=.012, sss_radius=(1., .6, .3))
    M['eye'] = []
    for n, c, r in (('white', 'white', .22), ('iris', 'iris', .18), ('pupil', 'ink', .12)):
        m, g = new('MISO eye ' + n)
        if n == 'iris': v = g.noise(95., 2., .5, g.coord('Rest', (1, 1, 1))); g.out(base=g.mix(g.math('MULTIPLY', g.map(v, .35, .7), .35), C['iris'], C['iris_light']))
        else: g.out(base=C[c])
        g.out(rough=r, spec=dict(white=.4, iris=.12, pupil=0.)[n], coat=dict(white=.35, iris=0., pupil=0.)[n], coat_rough=.02); M['eye'].append(m)          # the light in the eye is modelled: lamps must not draw a second one
    m, g = new('MISO glint'); g.b.inputs['Emission Color'].default_value = (1, .97, .92, 1); g.b.inputs['Emission Strength'].default_value = 1.6; g.out(base=(1, 1, 1, 1), rough=.4); M['glint_L'] = M['glint_R'] = m
    return M
def assign(M):
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith('WGT'): continue
        ms = M['eye'] if o.name.startswith('eye') else [M[o.name]] if o.name in M else None
        if ms: idx = [p.material_index for p in o.data.polygons]; o.data.materials.clear(); [o.data.materials.append(m) for m in ms]; o.data.polygons.foreach_set('material_index', idx)
def coordinates(obs):
    """Rest position on every part, and for the cups the place inside their own section: noise and wear stay put while the toy moves."""
    import numpy as np, props
    for n, o in obs.items():
        me = o.data; V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); P = V.reshape(-1, 3); me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', V)
        if n in ('bowl', 'ladle', 'stub'):
            Q = P if n == 'bowl' else ((P - props.LC) @ props.rot('Y', props.LTILT)) / props.LS; cup = n != 'bowl'; Q = np.c_[Q[:, :2], .0405 + (Q[:, 2] - .0300) * (props.RIM - .0405) / (props.LRIM - .0300)] if cup else Q; me.attributes.new('local', 'FLOAT_VECTOR', 'POINT').data.foreach_set('vector', Q.astype(np.float32).ravel()); r = np.hypot(Q[:, 0], Q[:, 1]); nz = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('normal', nz); nr = nz.reshape(-1, 3); bare = ((Q[:, 2] < .070) & (r < .1135)).astype(np.float32) * (n == 'bowl'); me.attributes.new('bare', 'FLOAT', 'POINT').data.foreach_set('value', bare); inn = ((Q[:, 2] > (.060 if cup else .075)) & ((nr[:, 0] * Q[:, 0] + nr[:, 1] * Q[:, 1] < -.05 * np.maximum(r, .01)) | (r < (.262 if cup else .197)) & (nr[:, 2] > (.25 if cup else .5)))).astype(np.float32) * (n != 'stub'); me.attributes.new('inside', 'FLOAT', 'POINT').data.foreach_set('value', inn)
def paper(colour):
    m, g = new('MISO ground'); n = g.noise(1.4, 3., .5); g.out(base=g.mix(g.math('MULTIPLY', n, .16), lin(colour), (0, 0, 0, 1)), rough=.8, spec=.12); g.bump(g.noise(260., 2., .6), .0006, .25); g.out(); return m
def ground(colour):
    """Another ground in a stage that stands already."""
    me = bpy.data.objects['sweep'].data; me.materials.clear(); me.materials.append(paper(colour)); next(n for n in bpy.context.scene.world.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = lin(colour)
def stage_floor(colour): ground(colour)                                                                # the same, for scripts that dress everything in clay and hit the floor too
def stage(scene, ground, warm=1.0):
    """Studio: one seamless sweep, a large warm key from the front left, a narrow neutral rim from the back right, a low fill."""
    import numpy as np
    s = scene; col = bpy.data.collections.new('Stage'); s.collection.children.link(col); piv = bpy.data.objects.new('stage_pivot', None); col.objects.link(piv)
    prof = [(-6, 0)] + [(1.6 + 1.5 * math.sin(a), 1.5 - 1.5 * math.cos(a)) for a in np.linspace(0, math.pi / 2, 24)] + [(3.1, 7)]; V = [(x, y, z) for y, z in prof for x in (-9, 9)]; F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)]; me = bpy.data.meshes.new('sweep'); me.from_pydata(V, [], F); me.shade_smooth(); fl = bpy.data.objects.new('sweep', me); col.objects.link(fl); fl.parent = piv
    me.materials.append(paper(ground))
    def area(n, loc, aim, size, power, colour, sy=None):
        l = bpy.data.lights.new(n, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size, sy or size; l.energy = power; l.color = colour; o = bpy.data.objects.new(n, l); col.objects.link(o); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.parent = piv; return o
    area('key', (-1.75, -1.75, 2.05), (0, 0, .42), 1.55, 62 * warm, (1, .89, .76)); area('rim', (1.55, 1.75, 1.55), (.05, 0, .55), .28, 34, (.92, .96, 1), 1.5); area('fill', (2.1, -1.9, .55), (0, 0, .35), 2.0, 13, (1, .86, .70)); area('top', (.1, .5, 2.7), (0, 0, .3), 1.3, 13, (1, .96, .9)).visible_glossy = False; area('wall', (-.4, 1.0, 2.9), (.1, 2.6, .75), 1.6, 46, (.90, .97, 1), 1.0).visible_glossy = False
    area('strip', (-.35, -2.6, .12), (0, 0, .16), .10, 5, (1, .95, .88), 1.5).rotation_euler.rotate_axis('Z', math.pi / 2)                       # one long soft line on the near side of the bowl
    w = s.world or bpy.data.worlds.new('w'); s.world = w; bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = lin(ground); bg.inputs[1].default_value = .35; cd = bpy.data.cameras.new('camera'); cd.lens = 85; cam = bpy.data.objects.new('camera', cd); col.objects.link(cam); s.camera = cam;
    s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.look = 'None'; s.view_settings.exposure = 0; return piv, cam
def engine(s, name, samples):
    if name == 'cycles':
        import textures; textures.gpu(); s.cycles.samples = samples; s.cycles.use_adaptive_sampling = True; s.cycles.use_denoising = True; s.cycles.denoiser = 'OPENIMAGEDENOISE'; s.cycles.max_bounces = 8
    else: s.render.engine = 'BLENDER_EEVEE'; s.eevee.taa_render_samples = samples; s.eevee.use_raytracing = True
if __name__ == '__main__':
    import pose, time
    a = sys.argv[sys.argv.index('--') + 1:]; s = bpy.context.scene; gr = a[6] if len(a) > 6 else 'sage'; ed = a[7] if len(a) > 7 else 'soak'; gr = EDITIONS[ed]['ground'] if gr == 'own' else gr; piv, cam = stage(s, GROUNDS.get(gr, gr)); t = pose.Toy(); M = materials(EDITIONS[ed]); assign(M); engine(s, a[4], int(a[5])); s.render.resolution_x = s.render.resolution_y = int(a[3])
    for q in a[1].split(','):
        p, v = q.split(':'); t.neutral(); pose.POSES[p](t); t.arm.update_tag(); bpy.context.view_layer.update(); pose.camera(s, piv, cam, v); s.render.filepath = os.path.join(a[0], f'{p}_{v}_{ed if ed != "soak" else gr}.png'); k = time.time(); bpy.ops.render.render(write_still=True); print('LOOK', p, v, gr, round(time.time() - k, 1), 's')
