"""MISO / 01 - GLB source files. run: ./run.sh py scripts/miso_export.py [desktop,mobile]
Builds one lighter copy of the toy per detail level, scaled to 18 cm in metres, and works out its printed layers on that very copy: a map made
for the full sculpt would not fit a light mesh, which shows as steps in thin lines.
Triangle budgets are per part; normals come from the exact sculpt fields, so a light mesh still shades like the master.
Clips: the loop, every pose and every face. Never saves over blender/miso_01.blend. tools/ (Node) compresses the results."""
import bpy, os, sys, time, json
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'scripts'))
sys.dont_write_bytecode = True
import miso_geo as G
S, FRAMES = 1.8, 144
OUT = os.path.join(ROOT, 'exports', 'source')
TEX, WEB = os.path.join(OUT, 'textures'), os.path.join(OUT, 'prints')
os.makedirs(TEX, exist_ok=True)
os.makedirs(WEB, exist_ok=True)
a = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
LODS = (a[0] if a else 'desktop,mobile').split(',')
# triangles (desktop, mobile)
BUDGET = {'Head': (26000, 9500), 'Body': (9000, 3200), 'Arm': (10000, 3600), 'Foot': (5000, 3000), 'Sole': (7000, 4600), 'Pod': (4500, 1600), 'Pod_Calyx': (700, 300),
          'Barrel_Hoop': (20000, 11500), 'Ladle_Bowl': (6000, 2400), 'Ladle_Calyx': (2000, 700), 'Eyelid': (2000, 800), 'Eyelid_Lower': (1500, 500), 'Eye': (1000, 500),
          'Soybean': (1300, 500), 'Mouth': (1300, 700)}
SIZE = {'MISO_Head': 2048, 'MISO_Body': 1024, 'MISO_Foot.R': 1024, 'MISO_Eyelid.L': 1024, 'MISO_Eyelid.R': 1024, 'MISO_Eye.L': 1024, 'MISO_Eye.R': 1024,
        'MISO_Soybean': 512, 'MISO_Pod.L': 256, 'MISO_Pod.R': 256}                      # every other part is one flat colour
FIELD = {'MISO_Head': G.head, 'MISO_Body': G.body, 'MISO_Ladle_Calyx': G.collar, 'MISO_Soybean': G.bean}
SIDED = {'MISO_Foot': G.foot, 'MISO_Sole': G.sole, 'MISO_Arm': G.arm, 'MISO_Pod': G.pod, 'MISO_Pod_Calyx': G.calyx, 'MISO_Eyelid': G.lid, 'MISO_Eyelid_Lower': G.lowlid}
s = bpy.context.scene
rig = bpy.data.objects['MISO_Rig']
toy = sorted(bpy.data.collections['MISO_Toy'].objects, key=lambda o: o.name)
mouth = bpy.data.objects['MISO_Mouth']
p = bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type = 'HIP'
p.get_devices()
for d in p.devices:
    d.use = d.type == 'HIP'
s.render.engine, s.cycles.device, s.cycles.samples, s.cycles.use_denoising = 'CYCLES', 'GPU', 16, False


def by_type(nt, typ):
    return next((n for n in nt.nodes if n.type == typ), None)


def bake(ob, socket, px, name):
    """Bakes one colour socket of the master material as flat emission."""
    nt = ob.data.materials[0].node_tree
    img = bpy.data.images.new(name, px, px, is_data=name.startswith('MIST'))
    tn, em = nt.nodes.new('ShaderNodeTexImage'), nt.nodes.new('ShaderNodeEmission')
    tn.image = img
    nt.nodes.active = tn
    nt.links.new(socket, em.inputs['Color'])
    out = by_type(nt, 'OUTPUT_MATERIAL')
    old = out.inputs['Surface'].links[0].from_socket
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type='EMIT', margin=16, use_clear=True)
    nt.links.new(old, out.inputs['Surface'])
    for n in (tn, em):
        nt.nodes.remove(n)
    return img


def save(img, path):
    img.filepath_raw, img.file_format = path, 'PNG'
    img.save()


t0 = time.time()
mats, info = {}, {}
for ob in toy:
    short = ob.name.replace('MISO_', '').replace('.', '_')
    nt = ob.data.materials[0].node_tree
    b = by_type(nt, 'BSDF_PRINCIPLED')
    new = bpy.data.materials.new('MISO_' + short)
    nb = by_type(new.node_tree, 'BSDF_PRINCIPLED')
    val, rgb = by_type(nt, 'VALUE'), by_type(nt, 'RGB')
    glass = b.inputs['Transmission Weight'].default_value > 0
    rough = val.outputs[0].default_value if val else b.inputs['Roughness'].default_value
    # glTF has no subsurface scattering: vinyl looks hard without it, so the delivered material is a little rougher and less mirror-like
    nb.inputs['Roughness'].default_value = rough if glass else min(1, rough + .09)
    nb.inputs['Specular IOR Level'].default_value = .5 if glass else .32
    for k in ('IOR', 'Transmission Weight', 'Coat Weight', 'Coat Roughness'):
        nb.inputs[k].default_value = b.inputs[k].default_value
    if ob.name in SIZE:
        sock = nt.nodes['BOUNCE'].inputs[6] if 'BOUNCE' in nt.nodes else b.inputs['Base Color']
        t = new.node_tree.nodes.new('ShaderNodeTexImage')          # filled per detail level by colour()
        new.node_tree.links.new(t.outputs['Color'], nb.inputs['Base Color'])
    else:
        nb.inputs['Base Color'].default_value = rgb.outputs[0].default_value if rgb else b.inputs['Base Color'].default_value
    mats[ob.name] = new

# ------------------------------------------------------------------ print maps, one set per detail level
PR = .012                                                # the maps store distances of +-0.012 toy heights, as in miso_build.py
PRINTS = {'Head': ('MISO_Head', 2048, (G.m_swash, G.m_grains)), 'Body': ('MISO_Body', 1024, (G.m_glyph,)), 'Heel': ('MISO_Foot.R', 768, (G.m_heel,)),
          'Eye': ('MISO_Eye.L', 768, (G.m_iris, G.m_pupil, G.m_dot)), 'Lash': ('MISO_Eyelid.L', 1024, (G.m_lash,)), 'Bean': ('MISO_Soybean', 512, (G.m_hilum,))}
MIST = {}


def places(ob, px, bleed=16):
    """Where every texel lies on the light mesh. Texels beside an island carry on in the plane of the nearest triangle, so both sides of a seam agree."""
    me = ob.data
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    tl, tv = np.empty(n * 3, np.int32), np.empty(n * 3, np.int32)
    me.loop_triangles.foreach_get('loops', tl)
    me.loop_triangles.foreach_get('vertices', tv)
    uv, co = np.empty(len(me.loops) * 2, np.float32), np.empty(len(me.vertices) * 3, np.float32)
    me.uv_layers[0].data.foreach_get('uv', uv)
    me.vertices.foreach_get('co', co)
    T, X = uv.reshape(-1, 2)[tl].reshape(-1, 3, 2).astype(float) * px - .5, co.reshape(-1, 3)[tv].reshape(-1, 3, 3).astype(float) / S
    e1, e2 = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]
    den = e1[:, 0] * e2[:, 1] - e2[:, 0] * e1[:, 1]
    den[np.abs(den) < 1e-9] = 1e-9

    def bary(t, P):
        d = P - T[t, 0]
        b = (d[:, 0] * e2[t, 1] - e2[t, 0] * d[:, 1]) / den[t]
        c = (e1[t, 0] * d[:, 1] - d[:, 0] * e1[t, 1]) / den[t]
        return np.stack([1 - b - c, b, c], 1)

    own = np.full((px, px), -1, np.int32)
    lo, hi = np.clip(np.floor(T.min(1)).astype(int), 0, px - 1), np.clip(np.ceil(T.max(1)).astype(int), 0, px - 1)
    for t in range(n):
        gx, gy = np.meshgrid(np.arange(lo[t, 0], hi[t, 0] + 1), np.arange(lo[t, 1], hi[t, 1] + 1))
        P = np.stack([gx.ravel(), gy.ravel()], 1)
        ok = (bary(np.full(len(P), t), P) > -1e-6).all(1)
        own[P[ok, 1], P[ok, 0]] = t
    for _ in range(bleed):
        for sh, ax in ((1, 0), (-1, 0), (1, 1), (-1, 1)):
            m = np.roll(own, sh, ax)
            edge = [slice(None), slice(None)]
            edge[ax] = 0 if sh == 1 else -1                 # nothing comes round from the far side of the map
            m[tuple(edge)] = -1
            own = np.where(own < 0, m, own)
    y, x = np.nonzero(own >= 0)
    t = own[y, x]
    w = bary(t, np.stack([x, y], 1).astype(float))
    near = np.clip(w, 0, None)
    near /= near.sum(1)[:, None]
    far, stay = np.einsum('ij,ijk->ik', w, X[t]), np.einsum('ij,ijk->ik', near, X[t])
    texel = np.sqrt(np.linalg.norm(np.cross(X[t, 1] - X[t, 0], X[t, 2] - X[t, 0]), axis=1) / np.abs(den[t]))
    wild = np.linalg.norm(far - stay, axis=1) > 2 * bleed * texel      # slivers have no reliable plane
    return y, x, np.where(wild[:, None], stay, far)


def print_maps(lod):
    os.makedirs(os.path.join(WEB, lod), exist_ok=True)
    made = {}
    for name, (ob_name, px, fields) in PRINTS.items():
        y, x, P = places(bpy.data.objects[ob_name], px)
        c = np.ones((px, px, 4), np.float32)
        for i, f in enumerate(fields):
            d = np.concatenate([f(q) for q in np.array_split(P, max(1, len(P) // 60000))])
            c[y, x, i] = np.clip(.5 + d / (2 * PR), 0, 1)
        if name in MIST:
            c[..., 2] = MIST[name]
        im = bpy.data.images.new(f'WEB_{lod}_{name}', px, px, is_data=True)
        im.pixels.foreach_set(c.ravel())
        save(im, os.path.join(WEB, lod, name + '.png'))
        made['PRINT_' + name] = im
    im = bpy.data.images.new(f'WEB_{lod}_Pod', *POD.shape[:2], is_data=True)
    im.pixels.foreach_set(POD.ravel())
    save(im, os.path.join(WEB, lod, 'Pod.png'))
    return made


def colour(ob, made, lod):
    """Base colour of a printed part, painted on the light mesh by the master's own material."""
    full_mat = MASTER[ob.name]
    ob.data.materials[0] = full_mat
    nt = full_mat.node_tree
    for n in nt.nodes:
        if n.type == 'TEX_IMAGE' and n.image and n.image.name.split('.')[0] in ORIGIN:
            ORIGIN.setdefault((full_mat.name, n.name), n.image.name.split('.')[0])
        if (full_mat.name, n.name) in ORIGIN:
            n.image = made[ORIGIN[full_mat.name, n.name]]
    b = by_type(nt, 'BSDF_PRINCIPLED')
    sock = nt.nodes['BOUNCE'].inputs[6] if 'BOUNCE' in nt.nodes else b.inputs['Base Color']
    img = bake(ob, sock.links[0].from_socket, SIZE[ob.name], 'T_' + ob.name.replace('MISO_', '').replace('.', '_') + '_BaseColor_' + lod)
    save(img, os.path.join(TEX, img.name + '.png'))
    ob.data.materials[0] = mats[ob.name]
    by_type(mats[ob.name].node_tree, 'TEX_IMAGE').image = img


MASTER = {o.name: o.data.materials[0] for o in toy}
ORIGIN = {'PRINT_' + n: None for n in PRINTS}
# the airbrushed mist is soft, so one bake from the full sculpt serves every detail level
for name, ob_name, px in (('Head', 'MISO_Head', 2048), ('Pod', 'MISO_Pod.L', 256)):
    ob = bpy.data.objects[ob_name]
    mr = next(n for n in ob.data.materials[0].node_tree.nodes if n.type == 'MAP_RANGE' and n.label.endswith('m_mist'))
    mist = bake(ob, mr.outputs['Result'], min(px, 1024), 'MIST_' + name)
    mist.scale(px, px)
    m = np.empty(px * px * 4, np.float32)
    mist.pixels.foreach_get(m)
    MIST[name] = m.reshape(px, px, 4)[..., 0]
POD = np.ones((256, 256, 4), np.float32)
POD[..., 2] = MIST.pop('Pod')
print('BAKED', round(time.time() - t0, 1), 's', flush=True)

# ------------------------------------------------------------------ clips: frame 0 first, poses held for two keys
keep = [x for x in bpy.data.actions if x.name.startswith(('MISO_', 'POSE_', 'FACE_'))]
for x in list(bpy.data.actions):
    if x not in keep:
        bpy.data.actions.remove(x)
for x in keep:
    for lay in x.layers:
        for st in lay.strips:
            for cb in st.channelbags:
                for fc in cb.fcurves:
                    for k in fc.keyframe_points:
                        k.co.x -= 1
                        k.handle_left.x -= 1
                        k.handle_right.x -= 1
                    if not x.name.startswith('MISO_'):
                        fc.keyframe_points.insert(1, fc.evaluate(0))
                    fc.update()


def use(act):
    for idb in (rig, mouth.data.shape_keys):
        idb.animation_data.action = act
        idb.animation_data.action_slot = next(x for x in act.slots if x.target_id_type == idb.id_type)


def stash():
    """The exporter takes every action for a rig, but for shape keys only the active one and those on NLA tracks. Without this the faces lose their open mouths."""
    ad = mouth.data.shape_keys.animation_data
    for act in bpy.data.actions:
        slot = next((x for x in act.slots if x.target_id_type == 'KEY'), None)
        if slot and act != ad.action:
            t = ad.nla_tracks.new()
            t.name, t.mute = act.name, True
            t.strips.new(act.name, 1, act).action_slot = slot


# ------------------------------------------------------------------ detail levels
def thin_mouth(ob, me, tris):
    """The mouth is a tube of rings with two shape keys, so it is thinned by leaving out rings and columns, the same ones in every shape."""
    M_ = 20
    N_ = len(me.vertices) // M_
    assert N_ * M_ == len(me.vertices)
    cols = np.arange(0, M_, 2)
    step = 1
    while 2 * len(cols) * len(range(0, N_, step)) > tris:
        step += 1
    rings = np.unique(np.append(np.arange(0, N_, step), N_ - 1))
    pick = (rings[:, None] * M_ + cols[None]).ravel()
    n, m = len(rings), len(cols)
    F = [(i * m + j, i * m + (j + 1) % m, (i + 1) * m + (j + 1) % m, (i + 1) * m + j) for i in range(n - 1) for j in range(m)]
    F += [tuple(range(m - 1, -1, -1)), tuple((n - 1) * m + j for j in range(m))]
    shapes = {}
    for k in me.shape_keys.key_blocks:
        c = np.empty(len(me.vertices) * 3, np.float32)
        k.data.foreach_get('co', c)
        shapes[k.name] = c.reshape(-1, 3)[pick]
    names = [g.name for g in ob.vertex_groups]
    new = bpy.data.meshes.new(me.name + '_thin')
    new.from_pydata(shapes['Basis'].tolist(), [], F)
    new.materials.append(mats[ob.name])
    idb = me.shape_keys.animation_data
    ob.data = new
    for nm in shapes:
        kb = ob.shape_key_add(name=nm, from_mix=False)
        kb.data.foreach_set('co', shapes[nm].ravel())
    sk = new.shape_keys
    sk.animation_data_create()
    if idb and idb.action:
        sk.animation_data.action = idb.action
    ob.vertex_groups.clear()
    for nm in names:
        g = ob.vertex_groups.new(name=nm)
        if nm == 'DEF_mouth':
            g.add(list(range(len(pick))), 1.0, 'REPLACE')
    return new


def light(ob, me0, tris):
    """Decimated copy of the master mesh with exact normals."""
    me = me0.copy()
    me.name = ob.name
    ob.data = me
    me.materials.clear()
    me.materials.append(mats[ob.name])
    me0.calc_loop_triangles()
    have = len(me0.loop_triangles)
    if me.shape_keys:
        me = thin_mouth(ob, me, tris)
    elif tris < have:
        dm = ob.modifiers.new('LOD', 'DECIMATE')
        dm.ratio, dm.use_collapse_triangulate = tris / have, True
        bpy.context.view_layer.objects.active = ob
        ob.modifiers.move(len(ob.modifiers) - 1, 0)
        bpy.ops.object.modifier_apply(modifier='LOD')
        me = ob.data
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    if me.shape_keys:
        return
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    V = co.reshape(-1, 3).astype(float) / S
    face = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('normal', face)
    face = face.reshape(-1, 3)
    f = FIELD.get(ob.name)
    if ob.name[:-2] in SIDED:
        fn, side = SIDED[ob.name[:-2]], ob.name[-1]
        f = lambda q: fn(q, side)
    if f:
        n = G.grad(f, V)
    else:
        bvh = BVHTree.FromPolygons([v.co for v in me0.vertices], [q.vertices for q in me0.loop_triangles])
        n = np.empty_like(V)
        for i, v in enumerate(me.vertices):
            hit, _, t, _ = bvh.find_nearest(v.co)
            tri = [me0.vertices[j] for j in me0.loop_triangles[t].vertices]
            w = np.linalg.lstsq(np.array([list(x.co) for x in tri]).T, np.array(hit), rcond=None)[0]
            n[i] = sum(np.array(x.normal) * k for x, k in zip(tri, w))
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-20
    odd = np.sum(n * face, 1) < .35                    # at a crease narrower than the light mesh the face normal is the better one
    n[odd] = face[odd]
    if 'Sole' in ob.name:
        # a long flat triangle that touches a pressed edge must not smear the slope of that edge across the flat
        corner = n[np.array([l.vertex_index for l in me.loops])]
        for q in me.polygons:
            ids, li = list(q.vertices), list(q.loop_indices)
            inner = V[ids] * .75 + V[ids].mean(0) * .25
            m = G.grad(f, inner)
            m /= np.linalg.norm(m, axis=1)[:, None] + 1e-20
            for k, l in enumerate(li):
                if m[k] @ corner[l] < .985:
                    corner[l] = m[k]
        me.normals_split_custom_set(corner.tolist())
    else:
        me.normals_split_custom_set_from_vertices(n.tolist())
    return int(odd.sum())


TWIN = {'MISO_Eyelid.R': 'MISO_Eyelid.L', 'MISO_Eye.R': 'MISO_Eye.L'}      # the same shape, moved sideways: one light mesh and one print map serve both


def twin(ob, src):
    me = src.data.copy()
    me.name = ob.name
    ob.data = me
    me.transform(Matrix.Translation(Vector(((G.EYES['R'] - G.EYES['L']) * S).tolist())))
    me.materials[0] = mats[ob.name]
    for g in ob.vertex_groups:
        g.name = g.name.replace('.L', '.R')


full = {o.name: o.data for o in toy}
bpy.data.collections['MISO_Rig'].hide_viewport = False
rig.scale = (.1, .1, .1)                                # 1 BU = 10 cm in the source, metres in glTF
s.unit_settings.scale_length = 1.0
report = {}
for lod in LODS:
    t0, rows = time.time(), {}
    for o in toy:
        kind = o.name[5:].split('.')[0]
        odd = twin(o, bpy.data.objects[TWIN[o.name]]) if o.name in TWIN else light(o, full[o.name], BUDGET[kind][lod == 'mobile'])
        rows[o.name] = (sum(len(q.vertices) - 2 for q in o.data.polygons), odd)
    made = print_maps(lod)
    for o in toy:
        if o.name in SIZE:
            colour(o, made, lod)
        for n in [x.name for x in o.data.attributes if x.name.startswith('m_')]:
            o.data.attributes.remove(o.data.attributes[n])
    use(bpy.data.actions['MISO_Loop_NodsOff'])
    stash()
    s.frame_start, s.frame_end = 0, FRAMES               # 144 == 0, so the clip closes exactly
    s.frame_set(0)
    bpy.ops.object.select_all(action='DESELECT')
    for o in toy + [rig]:
        o.hide_set(False)
        o.select_set(True)
    bpy.context.view_layer.objects.active = rig
    out = os.path.join(OUT, f'miso_01_{lod}_raw.glb')
    bpy.ops.export_scene.gltf(filepath=out, export_format='GLB', use_selection=True, export_yup=True, export_apply=False,
                              export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=True, export_frame_range=False,
                              export_def_bones=True, export_hierarchy_flatten_bones=False, export_anim_slide_to_zero=True, export_optimize_animation_size=True,
                              export_influence_nb=4, export_skins=True, export_morph=True, export_morph_normal=False, export_morph_animation=True, export_normals=True,
                              export_attributes=False, export_vertex_color='NONE', export_image_format='AUTO', export_materials='EXPORT', export_extras=False,
                              export_copyright='MISO / 01 character design. All rights reserved.')
    report[lod] = dict(triangles=sum(r[0] for r in rows.values()), parts={k[5:]: v[0] for k, v in rows.items()})
    print('GLB', lod, round(os.path.getsize(out) / 1e6, 2), 'MB', report[lod]['triangles'], 'tris, kept face normals', {k[5:]: v[1] for k, v in rows.items() if v[1]}, round(time.time() - t0, 1), 's', flush=True)
json.dump(report, open(os.path.join(OUT, 'report.json'), 'w'), indent=1)
