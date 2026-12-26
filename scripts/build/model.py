"""Builds the master file: meshes, unwrap, painted skin, skeleton, weights, materials.
blender -b --factory-startup --python scripts/build/model.py -- OUT.blend"""
import sys, os, math, json, hashlib, heapq, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'anim')]
import bpy, bmesh, numpy as np
from mathutils import Matrix, Vector
import form, cage, rig, parts, maps, paint, look
from form import A, unit
from fields import sstep
ROOT = os.path.dirname(HERE); CACHE = os.path.join(ROOT, 'build', 'cache'); os.makedirs(CACHE, exist_ok=True)
def put_mesh(name, V, P):
    me = bpy.data.meshes.new(name); me.from_pydata(np.asarray(V).tolist(), [], [tuple(int(i) for i in f) for f in P]); me.shade_smooth(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def floats(o, name, x): a = o.data.attributes.new(name, 'FLOAT', 'POINT'); a.data.foreach_set('value', np.asarray(x, np.float32))
def colours(o, C): a = o.data.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); a.data.foreach_set('color', np.c_[C, np.ones(len(C))].astype(np.float32).ravel())
def rest(o): a = o.data.attributes.new('rest', 'FLOAT_VECTOR', 'POINT'); V = co(o.data); a.data.foreach_set('vector', V.astype(np.float32).ravel())
def co(me): V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); return V.reshape(-1, 3).astype(float)
def weights(o, W):
    for b, w in W.items():
        g = o.vertex_groups.new(name=b); w = np.asarray(w); on = np.where(w > 1e-5)[0]; full = on[w[on] > .99999]; len(full) and g.add(full.tolist(), 1., 'REPLACE')
        for i in on[w[on] <= .99999]: g.add([int(i)], float(w[i]), 'REPLACE')
def set_uv(o, uv, name='UV'): l = o.data.uv_layers.get(name) or o.data.uv_layers.new(name=name); l.data.foreach_set('uv', np.asarray(uv, np.float32).ravel())
def loops(me): vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); return vi
# ------------------------------------------------------------------ unwrap of the skin
def seams(o, F):
    """Cuts along the back and round the neck, round the belly above the legs, round the soles and up behind each leg, round the arms and along the palm to each finger."""
    me = o.data; V = co(me); n = len(V); arm = F['arm']; low = (F['under'] > 0) | (F['leg'] != 0); mouth = F['mouth'] > 0; lipl = F['lipline'] > 0; bulb = (arm == 0) & ~low; az, s, r = paint.around(V); s = np.where(bulb, s, 0); bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table()
    back = bulb & (np.abs(np.abs(az) - 180) < .8) & (r > 2e-3) & ~mouth; neck = (lambda u: u[np.argmin(np.abs(u - .640))])(np.unique(np.round(s[back], 4)))
    for e in bm.edges:
        a, b = (v.index for v in e.verts); q = back[a] and back[b]
        if bulb[a] and bulb[b] and not (mouth[a] or mouth[b]): q = q or (abs(s[a] - neck) < 9e-4 and abs(s[b] - neck) < 9e-4) or len({any(low[v.index] for v in fc.verts) for fc in e.link_faces}) == 2
        q = q or (lipl[a] and lipl[b]); e.seam = bool(q)
    aset = set(np.where(arm != 0)[0].tolist())
    for e in bm.edges:
        a, b = (v.index for v in e.verts)
        if a in aset and b in aset and len({any(arm[v.index] == 0 for v in fc.verts) for fc in e.link_faces}) == 2: e.seam = True
    M = form.HAND; L = (V * np.c_[np.where(V[:, 0] < 0, -1, 1), np.ones((n, 2))] - form.WRI) @ M
    def path(start, goal, allowed, cost):
        D, P, h = {start.index: 0}, {}, [(0, start.index)]
        while h:
            d0, i = heapq.heappop(h)
            if i == goal.index: break
            if d0 > D[i]: continue
            for e in bm.verts[i].link_edges:
                j = e.other_vert(bm.verts[i]).index
                if j not in allowed: continue
                c = d0 + e.calc_length() * cost(i, j)
                if c < D.get(j, 1e9): D[j] = c; P[j] = (i, e); heapq.heappush(h, (c, j))
        i = goal.index
        while i != start.index: i, e = P[i]; e.seam = True
    palm_side = lambda i, j: 1 + 40 * max(0, (L[i][2] + L[j][2]) / 2 + .010 - .03 * (L[j][0] < -.01)) / .02
    for sd in (1, -1):
        side = [v for v in bm.verts if v.index in aset and V[v.index][0] * sd > 0]; near = lambda p: min(side, key=lambda v: np.linalg.norm(L[v.index] - A(p))); root = min((v for v in side if any(arm[e.other_vert(v).index] == 0 for e in v.link_edges)), key=lambda v: V[v.index][2]); w = near((0, 0, -.020)); path(root, w, aset, palm_side); palm = near((.042, 0, -.014)); path(w, palm, aset, palm_side)
        for tip in ((.0930, .0440, -.004), (.1035, -.0005, -.004), (.0885, -.0465, -.004), (.0425, .0680, -.0130)): path(palm, near(tip), aset, palm_side)
        sole = set(np.where((F['sole'] > 0) & (V[:, 0] * sd > 0))[0].tolist()); limb = {i for i in np.where(low & (V[:, 0] * sd > .02))[0].tolist() if i not in sole}; edge = [v for v in bm.verts if V[v.index][0] * sd > .02 and bulb[v.index] and any(low[e.other_vert(v).index] for e in v.link_edges)]
        for i in sole:
            for e in bm.verts[i].link_edges:
                f = [all(v.index in sole for v in fc.verts) for fc in e.link_faces]
                if any(f) != all(f): e.seam = True
        lo = max(sole, key=lambda i: V[i][1] - .5 * abs(V[i][0] - form.ANK[0] * sd)); hi = max(edge, key=lambda v: V[v.index][1] - .8 * abs(V[v.index][0] - form.HIP[0] * sd)); path(bm.verts[lo], hi, limb | {lo, hi.index}, lambda i, j: 1 + 40 * max(0, .02 - V[j][1]))
    bm.to_mesh(me); bm.free()
def unwrap(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', iterations=40, margin=.002); bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=.006, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.empty(len(o.data.loops) * 2, np.float32); o.data.uv_layers.active.data.foreach_get('uv', uv); return uv.reshape(-1, 2)
def cached(key, make):
    f = os.path.join(CACHE, key + '.npz')
    if os.path.exists(f): return dict(np.load(f))
    d = make(); np.savez(f, **d); return d
def sha(*a): h = hashlib.sha1(); [h.update(x if isinstance(x, bytes) else np.ascontiguousarray(x).tobytes()) for x in a]; return h.hexdigest()[:14]
def code(*names): return b''.join(open(os.path.join(HERE, n), 'rb').read() for n in names)
def open_sky(P, N, f, reach=.10):
    """Share of the sky a point sees, from distances: folds, armpits, between fingers."""
    w, t = 0., 0.
    for k, d in enumerate((.008, .018, .036, .065, .10)): g = .75 ** k; w += g * np.clip(f(P + N * d) / d, 0, 1); t += g
    return np.clip(w / t, 0, 1) ** 1.1
def evaluated(o, level):
    """Points, quads, corner UVs, point attributes and weights of the mesh after subdivision, without the skeleton."""
    keep = [(m, m.show_viewport) for m in o.modifiers]
    for m in o.modifiers: m.show_viewport = False
    s = o.modifiers.new('tmp', 'SUBSURF'); s.levels = s.render_levels = level; dg = bpy.context.evaluated_depsgraph_get(); dg.update(); e = o.evaluated_get(dg); me = e.to_mesh(preserve_all_data_layers=True, depsgraph=dg); V = co(me); vi = loops(me); Q = [tuple(p.vertices) for p in me.polygons]; uv = np.empty(len(vi) * 2, np.float32); l = me.uv_layers.get('UV'); l and l.data.foreach_get('uv', uv); out = dict(V=V, Q=Q, uv=uv.reshape(-1, 2), at={}); N = np.empty(len(V) * 3, np.float32); me.vertices.foreach_get('normal', N); out['N'] = N.reshape(-1, 3).astype(float)
    for a in me.attributes:
        if a.domain == 'POINT' and a.data_type == 'FLOAT': x = np.empty(len(V), np.float32); a.data.foreach_get('value', x); out['at'][a.name] = x
        if a.domain == 'POINT' and a.data_type == 'FLOAT_COLOR': x = np.empty(len(V) * 4, np.float32); a.data.foreach_get('color', x); out['col'] = x.reshape(-1, 4)[:, :3]
    names = [g.name for g in o.vertex_groups]; W = np.zeros((len(V), len(names)), np.float32)
    for v in me.vertices:
        for g in v.groups: W[v.index, g.group] = g.weight
    out['W'], out['bones'] = W, names; e.to_mesh_clear(); o.modifiers.remove(s)
    for m, k in keep: m.show_viewport = k
    return out
# ------------------------------------------------------------------ the parts
def skin():
    c = cached('cage_' + sha(code('cage.py', 'form.py', 'fields.py')), lambda: (lambda V, Q, F: dict(V=V, Q=Q, **{'F_' + k: x for k, x in F.items()}))(*cage.build())); F = {k[2:]: x for k, x in c.items() if k.startswith('F_')}; V, Q = c['V'], c['Q']
    o = put_mesh('skin', V, Q); weights(o, rig.skin_weights(V, Q, F)); inside = np.clip(F['mouth'], 0, 1); floats(o, 'in_mouth', inside); floats(o, 'lipline', np.clip(F['lipline'] + inside, 0, 1)); o.data.uv_layers.new(name='UV'); key = 'uv_' + sha(code('cage.py', 'form.py', 'fields.py'), open(__file__, 'rb').read().split(b'# ------------------------------------------------------------------ the parts')[0][-9000:])
    u = cached(key, lambda: (seams(o, F), dict(uv=unwrap(o)))[1]); set_uv(o, u['uv']); e = evaluated(o, 1); T = A([t for q in e['Q'] for t in ((0, 1, 2), (0, 2, 3))]).reshape(-1, 3); base = A([4 * i for i in range(len(e['Q']))]).repeat(2)[:, None]; cor = T + base; vi = A(e['Q']).ravel()
    def sky(): return dict(ao=open_sky(e['V'], e['N'], form.skin))
    ao = cached('sky_' + sha(e['V'].round(6)), sky)['ao']; look_key = os.path.join(CACHE, 'skin_' + sha(code('paint.py', 'maps.py'), e['V'].round(6), e['uv'].round(5)) + '.ok')
    if not os.path.exists(look_key) or not os.path.exists(os.path.join(maps.TEX, 'skin_base.png')): print('PAINT', maps.skin_maps(e['V'], vi[cor], e['uv'][cor], ao, e['at']['in_mouth'], e['at']['lipline'])); open(look_key, 'w').write('ok')
    return o
def ladle():
    import openvdb as vdb
    def make():
        h = .0013; lo, hi = form.TIP + A([-.045, -.115, -.120]), form.CUP + A([.115, .110, .100]); n = np.ceil((hi - lo) / h).astype(int) + 1; ax = [lo[k] + h * np.arange(n[k]) for k in range(3)]; Y, Z = np.meshgrid(ax[1], ax[2], indexing='ij'); D = np.stack([parts.ladle_sdf(np.c_[np.full(Y.size, x), Y.ravel(), Z.ravel()]).reshape(Y.shape) for x in ax[0]]).astype(np.float32); g = vdb.FloatGrid(4 * h); g.copyFromArray(np.clip(D, -4 * h, 4 * h)); g.transform = vdb.createLinearTransform(h); P, T, Q = g.convertToPolygons(0., 0.); T = [*map(tuple, T)] + [t for q in Q for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))]
        def grad(V): return np.stack([parts.ladle_sdf(V + e) - parts.ladle_sdf(V - e) for e in np.eye(3) * 6e-4], 1) / 1.2e-3
        def onto(V, k):
            for _ in range(k): g_ = grad(V); V = V - g_ * (parts.ladle_sdf(V) / np.maximum((g_ ** 2).sum(1), .3))[:, None]
            return V
        V = onto(P + lo, 3); f0 = A(T); a, b, c = (V[f0[:, i]] - V.mean(0) for i in range(3)); f0 = f0 if (a * np.cross(b, c)).sum() > 0 else f0[:, ::-1]                           # faces look outwards
        o = put_mesh('tmp', V, [tuple(map(int, t)) for t in f0]); bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o; m = o.modifiers.new('less', 'DECIMATE'); m.ratio = 9000 / len(f0); bpy.ops.object.modifier_apply(modifier='less'); me = o.data; V = onto(co(me), 2); F = A([tuple(p.vertices) for p in me.polygons]); N = grad(V); N /= np.linalg.norm(N, axis=1, keepdims=True); print('LADLE', len(V), len(F), 'off the form', float(np.abs(parts.ladle_sdf(V)).max()))
        bpy.data.objects.remove(o); return dict(V=V, F=F, N=N)
    d = cached('ladle3_' + sha(code('parts.py', 'form.py')), make); o = put_mesh('ladle', d['V'], [tuple(f) for f in d['F'].tolist()]); o.data.normals_split_custom_set_from_vertices(d['N'].tolist()); V = d['V']; q = V - form.TIP; neck = sstep(-.050, .010, q[:, 2]) * sstep(.045, .012, np.hypot(q[:, 0], q[:, 1])); inn = sstep(.006, -.004, np.linalg.norm((V - form.CUP - A([0, 0, .010])) / A([form.CUP_R, form.CUP_R * .95, form.CUP_D + .0045]), axis=1) - 1.); g = parts.PAL; C = np.ones((len(V), 3)) * g['wood']; C = maps.blend(C, g['wood_light'], inn * .65); C = maps.blend(C, maps.SK['wood'], neck); low = sstep(-.02, -.07, (V - form.CUP)[:, 2]); C = maps.blend(C, g['wood_dark'], low * .35); colours(o, C); weights(o, {'ladle': np.ones(len(V))}); return o
def simple(name, p):
    o = put_mesh(name, p['V'], p['P']); colours(o, p['C']); weights(o, p['W']); 'N' in p and o.data.normals_split_custom_set_from_vertices(p['N'].tolist()); return o
def bowl(ed):
    b = parts.bowl(); i, j, n, _ = b['ring']; az = -180 + 360. * i / n; V = b['V'].copy(); d = maps.relief(ed, az, j); S = A(form.SEC); t = np.gradient(S, axis=0); nr = unit(np.stack([t[:, 1], -t[:, 0]], 1)); a = np.radians(az); V += (np.stack([nr[j, 0] * np.sin(a), -nr[j, 0] * np.cos(a), nr[j, 1]], 1)) * d[:, None]; o = put_mesh('bowl', V, b['P']); weights(o, b['W']); vi = loops(o.data); k = np.repeat(np.arange(len(o.data.polygons)), [len(p.vertices) for p in o.data.polygons]); ii = i[vi]; hi = np.zeros(k[-1] + 1, bool); np.logical_or.at(hi, k, ii == n - 1); lo = np.zeros(k[-1] + 1, bool); np.logical_or.at(lo, k, ii == 0); wrap = (hi & lo)[k] & (ii == 0); u = (ii + n * wrap) / n; jj = j[vi]; m = len(form.SEC); pole = (jj == 0) | (jj == m - 1); fi = np.zeros(k[-1] + 1); cnt = np.zeros(k[-1] + 1); np.add.at(fi, k[~pole], u[~pole]); np.add.at(cnt, k[~pole], 1); u = np.where(pole, (fi / np.maximum(cnt, 1))[k], u); set_uv(o, np.c_[u, maps.v_of(jj)]) ; return o
def armature():
    a = bpy.data.armatures.new('MISO rig'); o = bpy.data.objects.new('MISO rig', a); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.object.mode_set(mode='EDIT')
    for n, b in rig.BONES.items(): e = a.edit_bones.new(n); e.head = b.p; e.tail = b.p + b.R[:, 1] * max(b.len, .006); e.align_roll(Vector(b.R[:, 2])); e.parent = a.edit_bones[b.parent] if b.parent else None; e.use_deform = b.deform; e.inherit_scale = 'FULL'
    bpy.ops.object.mode_set(mode='OBJECT'); err = max(np.abs(A(a.bones[n].matrix_local.to_3x3()) - b.R).max() for n, b in rig.BONES.items()); print('AXES', round(float(err), 5)); assert err < 2e-3; return o
def build(ed_id='ripple', broth_id='shinshu', level=1):
    """Everything in one scene; returns the objects."""
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(); s = bpy.context.scene; s.render.fps = 24; eds = {e['id']: e for e in json.load(open(os.path.join(ROOT, 'data', 'editions.json'), encoding='utf8'))}; brs = {e['id']: e for e in json.load(open(os.path.join(ROOT, 'data', 'broths.json'), encoding='utf8'))}; e, g = parts.eyes(); O = dict(skin=skin(), ladle=ladle(), eyes=simple('eyes', e), glint=simple('glint', g), face=simple('face', parts.face()), bean=simple('bean', parts.bean()), food=simple('food', parts.food()), sip=simple('sip', parts.sip()), broth=simple('broth', parts.broth()), bowl=bowl(eds[ed_id])); arm = armature(); M = look.materials(eds[ed_id], brs[broth_id])
    for n, o in O.items():
        rest(o); o.data.materials.append(M['broth' if n == 'sip' else n]); o.parent = arm; m = o.modifiers.new('skeleton', 'ARMATURE'); m.object = arm; m.use_deform_preserve_volume = False
        if n in ('skin', 'face'): u = o.modifiers.new('smooth', 'SUBSURF'); u.levels, u.render_levels = (0 if n == 'face' else level), (level if n != 'face' else 0); u.uv_smooth = 'PRESERVE_BOUNDARIES'
    O['rig'] = arm; return O
REST = None
def pose(arm, loc, frame=None):
    """Lays the solver's local transforms (name -> T, Q xyzw, S) on the skeleton."""
    global REST
    if REST is None:
        REST = {}
        for n, b in rig.BONES.items(): L = Matrix(b.R.tolist()).to_4x4(); L.translation = Vector(b.p); P = rig.BONES[b.parent] if b.parent else None; PM = Matrix(P.R.tolist()).to_4x4() if P else Matrix(); PM.translation = Vector(P.p) if P else Vector(); REST[n] = (PM.inverted() @ L).inverted()
    from mathutils import Quaternion
    for n, (T, Q, S) in loc.items():
        p = arm.pose.bones[n]; p.rotation_mode = 'QUATERNION'; p.matrix_basis = REST[n] @ Matrix.LocRotScale(Vector(T), Quaternion((Q[3], Q[0], Q[1], Q[2])), Vector(S))
        if frame is not None: p.keyframe_insert('location', frame=frame); p.keyframe_insert('rotation_quaternion', frame=frame); p.keyframe_insert('scale', frame=frame)
def at(out, i): return {n: tuple(out[n][k][i] for k in range(3)) for n in out}
if __name__ == '__main__':
    assert sys.argv[-1].endswith('.blend'), 'say where to save: -- ABSOLUTE/OUT.blend'
    t = time.time(); O = build(); [print(n, len(o.data.vertices), 'points') for n, o in O.items() if o.type == 'MESH']; bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1]); print('DONE', round(time.time() - t, 1), 's')
