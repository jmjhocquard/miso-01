"""MISO / 01 - main scene generator (run headless).

blender -b --factory-startup --python scripts/miso_build.py -- [--draft]
Writes blender/miso_01.blend : meshes, materials, rig, studio, packaging.
"""
import bpy, sys, os, math, time, hashlib, inspect
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from mathutils import Vector, Matrix, Quaternion

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import miso_geo as G

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
DRAFT = '--draft' in ARGS
Q = 1.5 if DRAFT else 1.0
S = 1.8                      # toy height in Blender units (1 BU = 10 cm -> 18 cm toy)
FRAMES = 144

PAL = dict(cream='F1E3C6', orange='E2661F', olive='6B7038', amber='D98A1E', ink='2E1F16',
           white='FFF6E4', bean='E9C98A', paper='A3B1BA', paper_lt='D6DEE2', olive_dk='4C5128', pod_tip='A9A344')


def lin(hexs):
    c = [int(hexs[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple([(v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for v in c] + [1.0])


# ------------------------------------------------------------------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.name = 'MISO_01'
scene.unit_settings.system = 'METRIC'
scene.unit_settings.scale_length = 0.1
scene.render.fps = 24
scene.frame_start, scene.frame_end = 1, FRAMES


def coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(c)
    return c


C_TOY = coll('MISO_Toy')
C_RIG = coll('MISO_Rig')
C_WGT = coll('MISO_Widgets')
C_STU = coll('MISO_Studio')
C_LGT = coll('MISO_Lights', C_STU)
C_CAM = coll('MISO_Cameras', C_STU)
C_BOX = coll('MISO_Packaging')
C_BOX.hide_render = True


# --------------------------------------------------------------- materials
def node(nt, typ, loc, **kw):
    n = nt.nodes.new(typ)
    n.location = loc
    for k, v in kw.items():
        setattr(n, k, v)
    return n


def principled(name):
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    return m, nt, b


PR = 0.012                  # print maps store distance in +-0.012 toy heights


def mask_node(nt, attr, y, edge=0.0011):
    """Layer mask. 'map:IMAGE:ch' reads a distance-field print map, anything else a vertex attribute."""
    r = node(nt, 'ShaderNodeMapRange', (-900, y), interpolation_type='SMOOTHSTEP')
    if attr.startswith('map:'):
        _, name, ch = attr.split(':')
        sp = nt.nodes.get('SPLIT ' + name)
        if sp is None:
            img = bpy.data.images.get(name) or bpy.data.images.new(name, 8, 8, is_data=True)
            t = node(nt, 'ShaderNodeTexImage', (-1500, y), interpolation='Cubic', image=img, extension='EXTEND')
            sp = node(nt, 'ShaderNodeSeparateColor', (-1200, y))
            sp.name = 'SPLIT ' + name
            nt.links.new(t.outputs['Color'], sp.inputs[0])
        e = 0.00045 / (2 * PR)
        r.inputs['From Min'].default_value, r.inputs['From Max'].default_value = .5 + e, .5 - e
        nt.links.new(sp.outputs[int(ch)], r.inputs['Value'])
    else:
        a = node(nt, 'ShaderNodeAttribute', (-1100, y), attribute_name=attr)
        r.inputs['From Min'].default_value = edge
        r.inputs['From Max'].default_value = -edge
        nt.links.new(a.outputs['Fac'], r.inputs['Value'])
    r.label = 'tampo edge: ' + attr
    return r.outputs['Result']


def vinyl(name, base, layers=(), rough=0.33, sss=0.10, coat=0.0, radius=(1.0, 0.45, 0.22), bounce=None):
    """Satin PVC: faint subsurface, broad sheen, printed layers from SDF masks."""
    m, nt, b = principled(name)
    L = nt.links
    b.location = (300, 0)
    rgb = node(nt, 'ShaderNodeRGB', (-700, 200))
    rgb.outputs[0].default_value = lin(PAL[base])
    col = rgb.outputs[0]
    rv = node(nt, 'ShaderNodeValue', (-700, -250))
    rv.outputs[0].default_value = rough
    ro = rv.outputs[0]
    SPEC = {'orange': .24, 'ink': .15, 'olive': .34, 'olive_dk': .30}      # saturated paint bleaches under a softbox, so its sheen is lower
    sv = node(nt, 'ShaderNodeMath', (-700, -380), operation='ADD')
    sv.inputs[0].default_value, sv.inputs[1].default_value = SPEC.get(base, .5), 0
    so = sv.outputs[0]
    for i, (attr, c, r, *soft) in enumerate(layers):
        f = mask_node(nt, attr, 100 - i * 260, *(soft[:1]))
        if len(soft) > 1:                   # airbrushed mist: limited opacity
            st = node(nt, 'ShaderNodeMath', (-700, 100 - i * 260), operation='MULTIPLY')
            L.new(f, st.inputs[0])
            st.inputs[1].default_value = soft[1]
            f = st.outputs[0]
        mx = node(nt, 'ShaderNodeMix', (-450 + i * 190, 200), data_type='RGBA')
        mx.inputs[0].default_value = 0
        L.new(f, mx.inputs[0])
        L.new(col, mx.inputs[6])
        mx.inputs[7].default_value = lin(PAL[c])
        col = mx.outputs[2]
        mr = node(nt, 'ShaderNodeMix', (-450 + i * 190, -250), data_type='FLOAT')
        L.new(f, mr.inputs[0])
        L.new(ro, mr.inputs[2])
        mr.inputs[3].default_value = r
        ro = mr.outputs[0]
        ms = node(nt, 'ShaderNodeMix', (-450 + i * 190, -390), data_type='FLOAT')
        L.new(f, ms.inputs[0])
        L.new(so, ms.inputs[2])
        ms.inputs[3].default_value = SPEC.get(c, .5)
        so = ms.outputs[0]
    # very low-frequency handling variation, so the satin highlight is not CG-flat
    nz = node(nt, 'ShaderNodeTexNoise', (-450, -520))
    nz.inputs['Scale'].default_value = 2.3
    nz.inputs['Detail'].default_value = 3
    tc = node(nt, 'ShaderNodeTexCoord', (-650, -520))
    L.new(tc.outputs['Object'], nz.inputs['Vector'])
    mr = node(nt, 'ShaderNodeMapRange', (-250, -520))
    mr.inputs['To Min'].default_value = -0.035
    mr.inputs['To Max'].default_value = 0.035
    L.new(nz.outputs[0], mr.inputs['Value'])
    ad = node(nt, 'ShaderNodeMath', (60, -300), operation='ADD')
    L.new(ro, ad.inputs[0])
    L.new(mr.outputs[0], ad.inputs[1])
    L.new(ad.outputs[0], b.inputs['Roughness'])
    if bounce:                              # studio trick: the light this part throws on its neighbours is neutral, its own colour is not
        lp = node(nt, 'ShaderNodeLightPath', (60, 420))
        bm = node(nt, 'ShaderNodeMix', (180, 300), data_type='RGBA')
        bm.name = 'BOUNCE'
        bm.inputs[7].default_value = lin(bounce)
        L.new(lp.outputs['Is Diffuse Ray'], bm.inputs[0])
        L.new(col, bm.inputs[6])
        col = bm.outputs[2]
    L.new(col, b.inputs['Base Color'])
    L.new(so, b.inputs['Specular IOR Level'])
    b.inputs['Subsurface Weight'].default_value = sss
    b.inputs['Subsurface Radius'].default_value = radius
    b.inputs['Subsurface Scale'].default_value = 0.040
    b.inputs['IOR'].default_value = 1.5
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = 0.18
    m.diffuse_color = lin(PAL[base])
    return m


def amber_mat():
    m, nt, b = principled('MISO_Amber_Resin')
    b.inputs['Base Color'].default_value = lin('FBC55C')
    b.inputs['Roughness'].default_value = 0.11
    b.inputs['IOR'].default_value = 1.46
    b.inputs['Transmission Weight'].default_value = 1.0
    b.inputs['Subsurface Weight'].default_value = 0.0
    m.diffuse_color = lin(PAL['amber'])
    m.surface_render_method = 'DITHERED'
    m.use_raytrace_refraction = True
    # product-shot convention: light passes the resin and leaves a honey-tinted shadow
    lp = node(nt, 'ShaderNodeLightPath', (0, 420))
    tr = node(nt, 'ShaderNodeBsdfTransparent', (0, 120))
    tr.inputs[0].default_value = (1.0, .955, .86, 1)
    mx = node(nt, 'ShaderNodeMixShader', (560, 200))
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    out.location = (760, 200)
    nt.links.new(lp.outputs['Is Shadow Ray'], mx.inputs[0])
    nt.links.new(b.outputs[0], mx.inputs[1])
    nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs['Surface'])
    return m


M = {
    'head': vinyl('MISO_Vinyl_Cream_Head', 'cream', [('m_mist', 'orange', 0.42, 0.13, 0.30), ('map:PRINT_Head:0', 'orange', 0.36), ('map:PRINT_Head:1', 'olive', 0.40)]),
    'body': vinyl('MISO_Vinyl_Cream_Body', 'cream', [('map:PRINT_Body:0', 'olive', 0.40)]),
    'arm': vinyl('MISO_Vinyl_Cream_Arm', 'cream'),
    'orange': vinyl('MISO_Vinyl_Orange', 'orange', rough=0.36, bounce='A08C74'),
    'heel': vinyl('MISO_Vinyl_Orange_Heel', 'orange', [('map:PRINT_Heel:0', 'cream', 0.42)], rough=0.36, bounce='A08C74'),
    'lid_o': vinyl('MISO_Vinyl_Orange_Lid', 'orange', [('map:PRINT_Lash:0', 'ink', 0.34)], rough=0.36),
    'lid_c': vinyl('MISO_Vinyl_Cream_Lid', 'cream', [('map:PRINT_Lash:0', 'ink', 0.34)], rough=0.38),
    'olive': vinyl('MISO_Vinyl_Olive', 'olive', rough=0.46, sss=0.04, radius=(0.45, 0.55, 0.15)),
    'olive_dk': vinyl('MISO_Vinyl_Olive_Dark', 'olive_dk', rough=0.48, sss=0.03, radius=(0.45, 0.55, 0.15)),
    'pod': vinyl('MISO_Vinyl_Olive_Pod', 'olive', [('m_mist', 'pod_tip', 0.48, 0.20, 0.75)], rough=0.48, sss=0.05, radius=(0.45, 0.55, 0.15)),
    'eye': vinyl('MISO_Eye_Gloss', 'white', [('map:PRINT_Eye:0', 'amber', 0.2), ('map:PRINT_Eye:1', 'ink', 0.2), ('map:PRINT_Eye:2', 'white', 0.2)],
                 rough=0.24, sss=0.03, coat=0.6),
    'ink': vinyl('MISO_Ink', 'ink', rough=0.62, sss=0.0),
    'bean': vinyl('MISO_Soybean', 'bean', [('map:PRINT_Bean:0', 'ink', 0.45)], rough=0.34),
    'amber': amber_mat(),
}


# ------------------------------------------------------------------ meshes
STATS = {}


def make(name, V, F, mat, attrs=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata((np.asarray(V) * S).tolist(), [], F.tolist() if hasattr(F, 'tolist') else [list(f) for f in F])
    me.validate()
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    for k, d in (attrs or {}).items():
        a = me.attributes.new(k, 'FLOAT', 'POINT')
        a.data.foreach_set('value', np.clip(np.asarray(d) * S, -0.5, 0.5).astype(np.float32))
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    C_TOY.objects.link(ob)
    STATS[name] = (len(V), len(F))
    return ob


CACHE = os.path.join(ROOT, 'blender', '.sdf_cache')
SRC = open(G.__file__, encoding='utf8').read()


def dep_key(fn, seen=None):
    """Source of everything a field depends on, so only edited parts are re-meshed."""
    seen = {} if seen is None else seen
    names, todo = set(), [fn.__code__]
    while todo:
        c = todo.pop()
        names |= set(c.co_names)
        todo += [k for k in c.co_consts if hasattr(k, 'co_names')]
    seen.setdefault('code:' + fn.__name__, inspect.getsource(fn).strip())
    for n in sorted(names):
        v = G.__dict__.get(n)
        if n in seen or v is None or n.startswith('__') or n in ('np', 'vdb', '_SW', '_BK'):
            continue
        if inspect.isfunction(v):
            seen[n] = ''
            dep_key(v, seen)
        elif not inspect.isbuiltin(v):
            seen[n] = repr(v)
    return seen


JOBS = []


def sdf_part(name, f, lo, hi, h, mat, masks=None, relax=8):
    """Queue a part. Meshing runs threaded and is cached on the geometry source."""
    JOBS.append((name, f, lo, hi, h * Q, mat, masks or {}, relax))
    return name


def solve(job):
    name, f, lo, hi, h, mat, masks, relax = job
    deps = [sorted(dep_key(g).items()) for g in [f, G.mesh_sdf] + [masks[k] for k in sorted(masks)]]
    key = hashlib.sha1(repr((deps, name, round(h, 6), relax, [[round(float(v), 5) for v in x] for x in (lo, hi)], sorted(masks))).encode()).hexdigest()[:16]
    fn = os.path.join(CACHE, f'{name}_{key}.npz')
    if os.path.exists(fn):
        z = np.load(fn)
        return z['V'], z['F'], {k: z['a_' + k] for k in masks}
    V, F, _ = G.mesh_sdf(f, lo, hi, h, relax)
    at = {k: np.asarray(g(V), float) for k, g in masks.items()}
    os.makedirs(CACHE, exist_ok=True)
    np.savez(fn, V=V, F=F, **{'a_' + k: v for k, v in at.items()})
    return V, F, at


def flush_parts():
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(solve, JOBS))
    for j, (V, F, at) in zip(JOBS, res):
        for k, v in PARTS.items():
            if v == j[0]:
                PARTS[k] = (make(j[0], V, F, j[5], at), V)


PARTS = {}
PARTS['head'] = sdf_part('MISO_Head', G.head, (-.40, -.33, .39), (.40, .30, 1.08), .0036, M['head'],
                         {'m_mist': G.m_mist_head})
PARTS['body'] = sdf_part('MISO_Body', G.body, (-.31, -.27, .02), (.31, .27, .50), .0022, M['body'])
PARTS['collar'] = sdf_part('MISO_Ladle_Calyx', G.collar, (.14, -.27, .70), (.42, .04, .98), .0018, M['olive_dk'])
PARTS['bean'] = sdf_part('MISO_Soybean', G.bean, (.24, -.24, .74), (.44, -.06, .93), .0030, M['bean'])
for s in 'LR':
    sg = 1 if s == 'L' else -1

    def box(x0, x1, y0, y1, z0, z1, sg=sg):
        a, b = sorted((x0 * sg, x1 * sg))
        return (a, y0, z0), (b, y1, z1)
    PARTS['foot' + s] = sdf_part(f'MISO_Foot.{s}', lambda p, s=s: G.foot(p, s), *box(-.01, .33, -.30, .18, -.02, .17), .0024, M['heel'] if s == 'R' else M['orange'])
    PARTS['sole' + s] = sdf_part(f'MISO_Sole.{s}', lambda p, s=s: G.sole(p, s), *box(-.01, .33, -.30, .18, -.02, .06), .0016, M['arm'])
    PARTS['arm' + s] = sdf_part(f'MISO_Arm.{s}', lambda p, s=s: G.arm(p, s), *box(.09, .52, -.20, .12, .04, .45), .0018, M['arm'])
    PARTS['pod' + s] = sdf_part(f'MISO_Pod.{s}', lambda p, s=s: G.pod(p, s), *box(.18, .51, -.12, .13, .33, .76), .0022, M['pod'], {'m_mist': G.m_mist_pod})
    PARTS['calyx' + s] = sdf_part(f'MISO_Pod_Calyx.{s}', lambda p, s=s: G.calyx(p, s), *box(.19, .44, -.07, .12, .57, .76), .0036, M['olive_dk'])
e = G.EYES['L']
PARTS['lidL'] = sdf_part('MISO_Eyelid.L', lambda p: G.lid(p, 'L'), e - .085, e + .085, .0016, M['lid_c'])
flush_parts()
lv, lf = G.lowlid_mesh('L')
PARTS['lowlidL'] = (make('MISO_Eyelid_Lower.L', lv, lf, M['arm']), lv)
# the two eyes are the same castings, so they share meshes, UVs and print maps
SHIFT = G.EYES['R'] - G.EYES['L']
for k, n, m_ in (('lid', 'MISO_Eyelid', 'lid_o'), ('lowlid', 'MISO_Eyelid_Lower', 'orange')):
    src, V = PARTS[k + 'L']
    F = [tuple(p_.vertices) for p_ in src.data.polygons]
    PARTS[k + 'R'] = (make(n + '.R', V + SHIFT, F, M[m_]), V + SHIFT)
ev, ef, euv = G.eye_mesh()
for s in 'LR':
    PARTS['eye' + s] = (make(f'MISO_Eye.{s}', ev + G.EYES[s], ef, M['eye']), ev + G.EYES[s])
    PARTS['eye' + s][0].data.uv_layers.new(name='UVMap').data.foreach_set('uv', euv.astype(np.float32).ravel())
bv, bf = G.bowl_lathe()
PARTS['bowl'] = (make('MISO_Ladle_Bowl', bv, bf, M['amber']), bv)
hv, hf, hring, hidx = G.hoop_braid()
PARTS['hoop'] = (make('MISO_Barrel_Hoop', hv, hf[:, ::-1], M['olive']), hv)


# mouth: a tapered ink tube with a 'gasp' morph
def mz(u):
    """Sleepy, lopsided line: almost flat, one corner tucked up."""
    return 0.507 + 0.0018 * math.sin(2.2 * u - .4) + 0.0085 * max(0, u - .15) ** 2 + 0.0015 * max(0, -u - .5)


OPEN = {'Gasp': (.004, .514, .0185, .0150), 'Yawn': (.006, .506, .0375, .0290)}     # centre x, z, half height, half width


def mouth_shape(gasp):
    n, m = 64, 20
    V = []
    for i in range(n):
        u = -math.cos(math.pi * (i + .4) / (n - .2))      # denser at the ends: a round outline
        if gasp:
            x, z = OPEN[gasp][0], OPEN[gasp][1] + OPEN[gasp][2] * u
            r = OPEN[gasp][3] * math.sqrt(1 - u * u)
            tx, tz = 0.0, 1.0
        else:
            x = 0.012 + 0.0425 * u
            z = mz(u)
            r = 0.0056 * math.sqrt(1 - abs(u) ** 6)
            dx, dz = 0.0425, (mz(u + .01) - mz(u - .01)) / .02
            l = math.hypot(dx, dz)
            tx, tz = dx / l, dz / l
        for j in range(m):
            a = 2 * math.pi * j / m
            nx, nz = (-tz, tx) if not gasp else (-1.0, 0.0)
            px, pz = x + nx * r * math.cos(a), z + nz * r * math.cos(a)
            # every mouth floats about 0.1 mm proud, so the facets of the skin never bite its outline
            y = G._front_y(G._head_core, px, pz) - (0.0008 if gasp else 0.0005)
            V.append((px, y - 0.28 * r * math.sin(a) * (1 if not gasp else 0.27), pz))        # inlaid, not a bead: 0.4 mm proud
    F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)]
    F += [tuple(range(m - 1, -1, -1)), tuple((n - 1) * m + j for j in range(m))]
    return V, F


V0, F0 = mouth_shape(None)
mouth = make('MISO_Mouth', V0, F0, M['ink'])
V1, _ = mouth_shape('Gasp')
mouth.shape_key_add(name='Basis')
kg = mouth.shape_key_add(name='Gasp', from_mix=False)
kg.value = 0.0
kg.data.foreach_set('co', (np.array(V1) * S).ravel())
ky = mouth.shape_key_add(name='Yawn', from_mix=False)
ky.value = 0.0
ky.data.foreach_set('co', (np.array(mouth_shape('Yawn')[0]) * S).ravel())
PARTS['mouth'] = (mouth, np.array(V0))

# --------------------------------------------------------------------- rig
arm_d = bpy.data.armatures.new('MISO_Rig')
rig = bpy.data.objects.new('MISO_Rig', arm_d)
C_RIG.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
EB = arm_d.edit_bones
crest_c = G.catmull(G.CREST, 10)[:, :3]
KN = [28, 45, 60, 75]
ck = [crest_c[i] for i in KN] + [crest_c[-1]]
CTRL = {  # name: (head, tail, parent, inherit_scale)
    'master': ((0, 0, 0), (0, .18, 0), None, 'FULL'),
    'body': ((0, 0, .10), (0, 0, .29), 'master', 'FULL'),
    'chest': ((0, 0, .29), (0, 0, .44), 'body', 'ALIGNED'),   # no shear: glTF cannot store it
    'head': ((0, 0, .45), (0, 0, .80), 'chest', 'AVERAGE'),   # ignores squash (volume stays 1) but follows the master scale
    'look': ((0, -.75, .603), (0, -.85, .603), 'head', 'FULL'),
    'mouth': ((.012, -.25, .513), (.012, -.30, .513), 'head', 'FULL'),
}
for i in range(4):
    CTRL[f'crest_{i + 1}'] = (ck[i], ck[i + 1], 'head' if i == 0 else f'crest_{i}', 'FULL')
CTRL['bowl'] = (ck[4], G.BOWL_C - G.A([0, 0, .03]), 'crest_4', 'FULL')
CTRL['bean'] = (G.BEAN_C, G.BEAN_C - G.A([0, 0, .055]), 'bowl', 'FULL')
for s in 'LR':
    sg = G.A([1 if s == 'L' else -1, 1, 1])
    ak = G.ankle(s)
    CTRL[f'foot.{s}'] = (ak, G.foot_point(s, 0, G.ANKLE[1] - .15, G.ANKLE[2]), 'master', 'FULL')      # pivots in the ankle ball
    CTRL[f'arm.{s}'] = (G.SHOULDER[s], G.WRIST * sg, 'chest', 'AVERAGE')
    CTRL[f'mitt.{s}'] = (G.WRIST * sg, (G.WRIST + G.MITT_R @ G.A([0, .006, -.13])) * sg, f'arm.{s}', 'FULL')
    pc = G.pod_curve(s) * sg
    n = len(pc) - 1
    ks = (0, .47, .70, 1.0)                                  # joints sit in the waists between the peas
    pk = [pc[int(round(k * n))] for k in ks]
    for i in range(3):
        CTRL[f'pod_{i + 1}.{s}'] = (pk[i], pk[i + 1], 'head' if i == 0 else f'pod_{i}.{s}', 'FULL')
    e = G.EYES[s]
    CTRL[f'lid.{s}'] = (e, e + G.A([0, -.11, 0]), 'head', 'FULL')
    CTRL[f'eye.{s}'] = (e, e + G.A([0, -.09, 0]), 'head', 'FULL')

for n, (h, t, par, inh) in CTRL.items():
    b = EB.new('CTRL_' + n)
    b.head, b.tail = Vector(h) * S, Vector(t) * S
    b.use_deform = False
    if par:
        b.parent = EB['CTRL_' + par]
    b.inherit_scale = inh
    b.use_connect = False
# mechanism bones: heel and toe roll on the ground, a half-turn wrist, lower lids that make room for wide eyes
MCH = {}
for s in 'LR':
    MCH[f'toe.{s}'] = (G.foot_point(s, .0035, G.TOE_Y), G.foot_point(s, .0035, G.TOE_Y - .06), f'CTRL_foot.{s}')
    MCH[f'heel.{s}'] = (G.foot_point(s, .0035, G.HEEL_Y), G.foot_point(s, .0035, G.HEEL_Y - .06), f'MCH_toe.{s}')
    MCH[f'sole.{s}'] = (*CTRL[f'foot.{s}'][:2], f'MCH_heel.{s}')
    MCH[f'fore.{s}'] = (*CTRL[f'mitt.{s}'][:2], f'CTRL_arm.{s}')
    MCH[f'lowlid.{s}'] = (*CTRL[f'lid.{s}'][:2], 'CTRL_head')
    MCH[f'cup.{s}'] = (*CTRL[f'arm.{s}'][:2], 'CTRL_chest')       # the shoulder cup ignores the squash, like the ball inside it
for n, (h, t, par) in MCH.items():
    b = EB.new('MCH_' + n)
    b.head, b.tail = Vector(h) * S, Vector(t) * S
    b.use_deform = False
    b.parent = EB[par]
    if n.startswith('cup'):
        b.inherit_scale = 'AVERAGE'
SRC_OF = {n: 'CTRL_' + n for n in CTRL if n not in ('look', 'master')}
SRC_OF.update({f'foot.{s}': f'MCH_sole.{s}' for s in 'LR'})
SRC_OF.update({f'{k}.{s}': f'MCH_{k}.{s}' for k in ('fore', 'lowlid', 'cup') for s in 'LR'})
DEF = list(SRC_OF)
b = EB.new('DEF_root')
b.head, b.tail = Vector((0, 0, 0)), Vector((0, .12 * S, 0))
b.use_deform = True
for n in DEF:
    d = EB.new('DEF_' + n)
    c = EB[SRC_OF[n]]
    d.head, d.tail, d.roll = c.head, c.tail, c.roll
    d.parent = EB['DEF_root']      # flat deform skeleton: non-uniform squash stays shear-free in glTF
    d.use_deform = True
bpy.ops.object.mode_set(mode='OBJECT')
cc = arm_d.collections.new('Controls')
cm = arm_d.collections.new('Mechanism')
cd = arm_d.collections.new('Deform')
for b in arm_d.bones:
    {'CTRL': cc, 'MCH_': cm, 'DEF_': cd}[b.name[:4]].assign(b)
cm.is_visible = cd.is_visible = False
PB = rig.pose.bones
c = PB['DEF_root'].constraints.new('COPY_TRANSFORMS')
c.target, c.subtarget = rig, 'CTRL_master'
for n in DEF:
    c = PB['DEF_' + n].constraints.new('COPY_TRANSFORMS')
    c.name = 'Follow control'
    c.target, c.subtarget = rig, SRC_OF[n]


def roll_driver(bone, expr, foot):
    """Foot roll in degrees on the foot control: positive lifts the heel over the toe, negative lifts the toe over the heel."""
    p = PB[bone]
    p.rotation_mode = 'XYZ'
    ax = Vector((1, 0, 0)) if abs(p.bone.matrix_local.to_3x3().col[0].x) > .5 else Vector((0, 0, 1))
    i = 0 if ax.x else 2
    sgn = 1 if p.bone.matrix_local.to_3x3().col[i].x > 0 else -1
    d = p.driver_add('rotation_euler', i).driver
    d.type = 'SCRIPTED'
    v = d.variables.new()
    v.name = 'roll'
    v.targets[0].id = rig
    v.targets[0].data_path = f'pose.bones["{foot}"]["roll"]'
    d.expression = f'{sgn} * radians({expr})'


for s in 'LR':
    ft = PB[f'CTRL_foot.{s}']
    ft['roll'] = 0.0
    ft.id_properties_ui('roll').update(min=-35, max=45, soft_min=-35, soft_max=45, description='Degrees. + lifts the heel over the toe, - lifts the toe over the heel')
    roll_driver(f'MCH_toe.{s}', 'max(roll, 0)', ft.name)
    roll_driver(f'MCH_heel.{s}', 'min(roll, 0)', ft.name)
    c = PB[f'MCH_fore.{s}'].constraints.new('COPY_ROTATION')          # half of the wrist bend, about the same pivot
    c.name = 'Half wrist'
    c.target, c.subtarget = rig, f'CTRL_mitt.{s}'
    c.owner_space = c.target_space = 'LOCAL'
    c.influence = .5
    c = PB[f'MCH_lowlid.{s}'].constraints.new('TRANSFORM')            # wide eyes: the lower lid gives way
    c.name = 'Wide eye'
    c.target, c.subtarget = rig, f'CTRL_lid.{s}'
    c.owner_space = c.target_space = 'LOCAL'
    c.map_from = c.map_to = 'ROTATION'
    c.map_to_x_from = 'X'
    x_ = 1 if PB[f'CTRL_lid.{s}'].bone.matrix_local.to_3x3().col[0].x > 0 else -1
    c.from_min_x_rot, c.from_max_x_rot = sorted((math.radians(-46) * x_, math.radians(-24) * x_))
    lo_, hi_ = math.radians(15) * x_, 0.0
    c.to_min_x_rot, c.to_max_x_rot = (lo_, hi_) if x_ > 0 else (hi_, lo_)
    c.map_to_y_from = 'Y'                                             # and it takes half of the upper lid's slope, so their corners never cross
    c.from_min_y_rot, c.from_max_y_rot, c.to_min_y_rot, c.to_max_y_rot = (math.radians(a) for a in (-20, 20, -10, 10))
for s in 'LR':
    c = PB[f'CTRL_eye.{s}'].constraints.new('DAMPED_TRACK')
    c.name = 'Look at'
    c.target, c.subtarget, c.track_axis = rig, 'CTRL_look', 'TRACK_Y'
    c.influence = 0.9
    c = PB[f'CTRL_lid.{s}'].constraints.new('LIMIT_ROTATION')
    c.name = 'Lid travel limit'
    c.owner_space = 'LOCAL'
    c.use_limit_x = True
    c.min_x, c.max_x = math.radians(-85), math.radians(G.LID_SHUT + 1.5)


def widget(kind):
    n = f'WGT_{kind}'
    if n in bpy.data.objects:
        return bpy.data.objects[n]
    me = bpy.data.meshes.new(n)
    k = 32
    P, E = [], []

    def ring(ax):
        o = len(P)
        for i in range(k):
            a = 2 * math.pi * i / k
            v = [math.cos(a), math.sin(a)]
            v.insert(ax, 0)
            P.append(v)
            E.append((o + i, o + (i + 1) % k))
    for ax in {'circle': (1,), 'ball': (0, 1, 2)}[kind]:
        ring(ax)
    me.from_pydata(P, E, [])
    o = bpy.data.objects.new(n, me)
    C_WGT.objects.link(o)
    return o


WS = {'master': ('circle', .50, 'THEME09'), 'body': ('circle', .34, 'THEME09'), 'chest': ('circle', .28, 'THEME09'),
      'head': ('circle', .40, 'THEME01'), 'look': ('ball', .035, 'THEME01'), 'bean': ('ball', .05, 'THEME02')}
for n in CTRL:
    k, r, th = WS.get(n, ('circle', .075, 'THEME03' if n.endswith('.L') else 'THEME04' if n.endswith('.R') else 'THEME02'))
    p = PB['CTRL_' + n]
    p.custom_shape = widget(k)
    p.use_custom_shape_bone_size = False
    p.custom_shape_scale_xyz = (r * S,) * 3
    p.color.palette = th
    if n == 'master':
        p.custom_shape_rotation_euler = (math.radians(90), 0, 0)
    if n.startswith('lid'):
        p.rotation_mode = 'XYZ'
C_WGT.hide_render = True
rig.show_in_front = True


# ----------------------------------------------------------------- weights
def sst(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def bind(ob, W):
    ob.parent = rig
    md = ob.modifiers.new('MISO_Rig', 'ARMATURE')
    md.object = rig
    tot = sum(W.values())
    for n, w in W.items():
        w = np.broadcast_to(w / tot, (len(ob.data.vertices),))
        vg = ob.vertex_groups.new(name='DEF_' + n)
        q = np.round(w, 3)
        for v in np.unique(q):
            if v > 0:
                vg.add(np.nonzero(q == v)[0].tolist(), float(v), 'REPLACE')


def chain(V, curve, knots, names, blend):
    """Weights along a curve parameter with smooth cross-fades at joints."""
    _, t = G.polyline(V, curve)
    W = {}
    ups = [np.ones(len(V))] + [sst(k - blend, k + blend, t) for k in knots] + [np.zeros(len(V))]
    for i, n in enumerate(names):
        W[n] = np.clip(ups[i] - ups[i + 1], 0, 1) + 1e-9
    return W


one = 1.0
for k, n in (('collar', 'bowl'), ('bowl', 'bowl'), ('bean', 'bean'), ('mouth', 'mouth')):
    bind(PARTS[k][0], {n: one})
def torso_w(V):
    wf = 1 - sst(.112, .215, V[:, 2])                          # the leg ends belong to the shoes, so an ankle never opens
    side = sst(-.05, .05, V[:, 0])
    ch = sst(.19, .33, V[:, 2])
    cup = {s: 1 - sst(.056, .110, np.linalg.norm(V - G.SHOULDER[s], axis=1)) for s in 'LR'}
    k = 1 - cup['L'] - cup['R']
    return {'body': k * (1 - wf) * (1 - ch) + 1e-9, 'chest': k * (1 - wf) * ch, 'foot.L': k * wf * side, 'foot.R': k * wf * (1 - side), 'cup.L': cup['L'], 'cup.R': cup['R']}


ob, V = PARTS['body']
bind(ob, torso_w(V))
bind(PARTS['hoop'][0], {k: v[hidx] for k, v in torso_w(hring).items()})
ob, V = PARTS['head']
cum = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(crest_c, axis=0), axis=1))])
cum /= cum[-1]
W = chain(V, crest_c, [cum[i] for i in KN[1:]], ['crest_1', 'crest_2', 'crest_3', 'crest_4'], .10)
dc, tc = G.polyline(V, crest_c)
wr = np.where((tc > cum[48]) & (dc < .045), 0.0, 1 - sst(.850, .935, V[:, 2]))
for k in W:
    W[k] = W[k] * (1 - wr)
W['head'] = wr + 1e-9
bind(ob, W)
for s in 'LR':
    sg = G.A([1 if s == 'L' else -1, 1, 1])
    bind(PARTS['foot' + s][0], {f'foot.{s}': one})
    bind(PARTS['sole' + s][0], {f'foot.{s}': one})
    bind(PARTS['lowlid' + s][0], {f'lowlid.{s}': one})
    bind(PARTS['lid' + s][0], {f'lid.{s}': one})
    bind(PARTS['eye' + s][0], {f'eye.{s}': one})
    bind(PARTS['calyx' + s][0], {'head': one})
    ob, V = PARTS['pod' + s]
    bind(ob, chain(V, G.pod_curve(s) * sg, [.47, .70], [f'pod_{i}.{s}' for i in (1, 2, 3)], .10))
    ob, V = PARTS['arm' + s]
    a_, f_, k_ = G.arm_w(V, s)
    bind(ob, {f'arm.{s}': a_ + 1e-9, f'fore.{s}': f_, f'mitt.{s}': k_})

# ------------------------------------------------------------------ studio
AZ = math.radians(-19)       # camera orbits towards the painted eye
studio = bpy.data.objects.new('STUDIO_Pivot', None)
C_STU.objects.link(studio)
studio.rotation_euler = (0, 0, AZ)
studio.empty_display_size = .3


def cyc():
    y0, R = 1.6, 7.0            # very long sweep: no horizon line behind the toy
    prof = [(-10, 0.0), (y0, 0.0)]
    prof += [(y0 + R * math.sin(a), R - R * math.cos(a)) for a in np.linspace(0, math.pi / 2, 48)[1:]]
    prof += [(y0 + R, 14)]
    V, F = [], []
    for y, z in prof:
        V += [(-14, y, z), (14, y, z)]
    for i in range(len(prof) - 1):
        F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    me = bpy.data.meshes.new('STUDIO_Cyclorama')
    me.from_pydata(V, [], F)
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    m, nt, b = principled('STUDIO_Paper')
    # hand-painted paper sweep: cool blue-grey, the complement of the orange, with a lighter pool behind the toy
    tc = node(nt, 'ShaderNodeTexCoord', (-900, 0))
    vm = node(nt, 'ShaderNodeVectorMath', (-700, 0), operation='DISTANCE')
    vm.inputs[1].default_value = (-.2, 4.6, 1.3)
    mr = node(nt, 'ShaderNodeMapRange', (-500, 0), interpolation_type='SMOOTHERSTEP')
    mr.inputs['From Min'].default_value, mr.inputs['From Max'].default_value = 6.6, 1.2
    mx = node(nt, 'ShaderNodeMix', (-250, 0), data_type='RGBA')
    mx.inputs[6].default_value, mx.inputs[7].default_value = lin(PAL['paper']), lin(PAL['paper_lt'])
    nt.links.new(tc.outputs['Object'], vm.inputs[0])
    nt.links.new(vm.outputs['Value'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], mx.inputs[0])
    ao = node(nt, 'ShaderNodeAmbientOcclusion', (-100, -260), samples=12)      # contact shadow within a few millimetres of whatever stands on the paper
    ao.inputs['Distance'].default_value = .055
    am = node(nt, 'ShaderNodeMapRange', (80, -260))
    am.inputs['To Min'].default_value = .42
    cm = node(nt, 'ShaderNodeMix', (120, 0), data_type='RGBA', blend_type='MULTIPLY')
    cm.inputs[0].default_value = 1
    nt.links.new(ao.outputs['AO'], am.inputs['Value'])
    nt.links.new(mx.outputs[2], cm.inputs[6])
    nt.links.new(am.outputs['Result'], cm.inputs[7])
    nt.links.new(cm.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = .85
    b.inputs['Specular IOR Level'].default_value = .25
    me.materials.append(m)
    o = bpy.data.objects.new('STUDIO_Cyclorama', me)
    C_STU.objects.link(o)
    o.parent = studio
    return o


cyc()


def look_at(o, tgt):
    o.rotation_euler = (Vector(tgt) - o.location).to_track_quat('-Z', 'Y').to_euler()


def area(name, loc, tgt, size, power, col=(1, 1, 1), sy=None, spread=180):
    d = bpy.data.lights.new(name, 'AREA')
    d.energy = power
    d.color = col
    d.shape = 'RECTANGLE'
    d.size, d.size_y = size, sy or size
    d.spread = math.radians(spread)
    o = bpy.data.objects.new(name, d)
    C_LGT.objects.link(o)
    o.location = loc
    look_at(o, tgt)
    o.parent = studio
    return o


area('KEY_Softbox', (-3.6, -3.7, 4.2), (0, 0, .95), 1.7, 430, (1, .970, .93))
area('FILL_Bounce', (4.4, -3.6, 1.5), (0, 0, .8), 3.4, 46, (.93, .96, 1))
area('CARD_Chin', (.1, -2.3, .30), (0, -.1, .92), 1.5, 9, (1, .99, .97))
area('RIM_Strip', (2.9, 2.3, 2.3), (.25, 0, 1.0), .5, 300, (1, .94, .85), sy=2.8)
area('RIM_Cool', (-3.0, 2.8, 2.6), (-.3, 0, 1.1), .5, 110, (.93, .97, 1), sy=2.4)
area('BOWL_Backlight', (1.9, 1.7, 1.15), (.60, -.25, 1.47), .40, 30, (1, .92, .76), spread=70)
area('BACKDROP_Glow', (0, .6, 6.8), (0, 4.2, .4), 4.5, 330, (1, .985, .94))
# accents touch the toy only, so they never spill on the paper sweep
for n in ('RIM_Strip', 'RIM_Cool', 'BOWL_Backlight', 'CARD_Chin'):
    bpy.data.objects[n].light_linking.receiver_collection = C_TOY
dry = bpy.data.collections.new('LINK_Toy_Without_Bowl')
for o in C_TOY.objects:
    if o != PARTS['bowl'][0]:
        dry.objects.link(o)
bpy.data.objects['RIM_Strip'].light_linking.receiver_collection = dry
paper = bpy.data.collections.new('LINK_Paper_Only')
paper.objects.link(bpy.data.objects['STUDIO_Cyclorama'])
bpy.data.objects['BACKDROP_Glow'].light_linking.receiver_collection = paper
ladle = bpy.data.collections.new('LINK_Ladle_Only')
for k in ('bowl', 'bean'):
    ladle.objects.link(PARTS[k][0])
bpy.data.objects['BOWL_Backlight'].light_linking.receiver_collection = ladle
nb = bpy.data.collections.new('LINK_Key_Ignores_Bean')          # the bean would print a muddy spot through the resin
for i, k in enumerate(('bean', 'collar')):                    # ... and the collar a hard streak on the temple
    nb.objects.link(PARTS[k][0])
    nb.collection_objects[i].light_linking.link_state = 'EXCLUDE'
bpy.data.objects['KEY_Softbox'].light_linking.blocker_collection = nb
nl = bpy.data.collections.new('LINK_Rim_Ignores_Ladle')         # its honey-tinted shadow fell on the temple and read as a dent
for i, k in enumerate(('bowl', 'bean', 'collar')):
    nl.objects.link(PARTS[k][0])
    nl.collection_objects[i].light_linking.link_state = 'EXCLUDE'
bpy.data.objects['RIM_Strip'].light_linking.blocker_collection = nl
w = bpy.data.worlds.new('MISO_World')
scene.world = w
bg = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
bg.inputs[0].default_value = lin('C6CED4')
bg.inputs[1].default_value = .15


def cam(name, loc, tgt, lens, fstop=None, focus=None, parent=studio):
    d = bpy.data.cameras.new(name)
    d.lens = lens
    d.sensor_width = 36
    o = bpy.data.objects.new(name, d)
    C_CAM.objects.link(o)
    o.location = loc
    look_at(o, tgt)
    o.parent = parent
    if fstop:
        d.dof.use_dof = True
        d.dof.aperture_fstop = fstop
        d.dof.focus_distance = (Vector(focus or tgt) - Vector(loc)).length
    return o


scene.camera = cam('CAM_Hero', (0.10, -6.65, 1.13), (0.10, 0, .885), 95)


def shot(name, az, tgt, dist, lens=85, daz=0, el=4, fstop=None, res=(1080, 1350), box=0, act='POSE_Hero'):
    """Camera in studio space. az = studio azimuth for this shot, so light always follows the lens."""
    t = Matrix.Rotation(-math.radians(az), 3, 'Z') @ (Vector(tgt) * S)
    d = Vector((math.sin(math.radians(daz)) * math.cos(math.radians(el)), -math.cos(math.radians(daz)) * math.cos(math.radians(el)), math.sin(math.radians(el))))
    o = cam(name, t + d * dist, t, lens, fstop)
    o['studio_az'], o['res_x'], o['res_y'], o['show_box'], o['action'] = az, res[0], res[1], box, act
    return o


h_ = bpy.data.objects['CAM_Hero']
h_['studio_az'], h_['res_x'], h_['res_y'], h_['show_box'], h_['action'] = -19, 1080, 1350, 0, 'POSE_Hero'
shot('CAM_Loop', -19, (.03, 0, .550), 7.45, act='MISO_Loop_NodsOff')
shot('CAM_Pack', -19, (-.47, .10, .530), 9.9, el=5, res=(1620, 1080), box=1)
shot('CAM_Detail_Ladle', -19, (.372, -.19, .845), 1.98, daz=26, el=21, fstop=1.8)
shot('CAM_Detail_Face', -38, (.055, -.12, .745), 3.85, el=4, fstop=2.2, res=(1290, 1350))
shot('CAM_Detail_Hoop', -30, (-.10, -.15, .114), 3.05, el=8, fstop=2.2, res=(1600, 1350))
shot('CAM_Detail_Back', 160, (.115, .05, .45), 6.0, el=4, fstop=2.8)
for nm, az in (('Front', 0), ('Side', 90), ('Back', 180), ('ThreeQuarter', 38)):
    shot('CAM_Turn_' + nm, az, (.03 if nm in ('Front', 'ThreeQuarter') else 0, 0, .52), 6.7, el=3, res=(1080, 1350), act='POSE_Neutral')
bpy.context.view_layer.update()

# ------------------------------------------------------------------ render
r = scene.render
r.resolution_x, r.resolution_y = 1080, 1350
r.engine = 'CYCLES'
scene.cycles.samples = 256
scene.cycles.use_denoising = True
scene.cycles.max_bounces = 12
scene.cycles.transmission_bounces = 12
scene.cycles.caustics_refractive = scene.cycles.caustics_reflective = False      # the resin threw a bright patch on the temple that read as a dent
scene.view_settings.view_transform = 'Khronos PBR Neutral'
scene.view_settings.look = 'None'
scene.eevee.use_raytracing = True
scene.eevee.taa_render_samples = 48

for fn in ('miso_uv.py', 'miso_print.py', 'miso_pack.py', 'miso_anim.py'):
    p = os.path.join(ROOT, 'scripts', fn)
    if os.path.exists(p) and '--no-extra' not in ARGS:
        exec(compile(open(p, encoding='utf8').read(), p, 'exec'))

os.makedirs(os.path.join(ROOT, 'blender'), exist_ok=True)
out = os.path.join(ROOT, 'blender', 'miso_01.blend')
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print('STATS', sum(v[0] for v in STATS.values()), 'verts', STATS)
print('SAVED', out)
