"""Seams, unwrap and packing. Seams follow the loops of the cage and hide at the back, under the arms and below the broth.
Test: blender -b scripts/blend/wip.blend --python scripts/build/uv.py -- OUTDIR"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, numpy as np
import skin, props
from skin import A, UL, FL, WRI, HX, HZ, FWD
def seams_skin(V, F_arm, s_line):
    """Edge test for the skin: takes two vertex indices, says whether the edge is a seam."""
    s = np.where(s_line > 0, s_line, V[:, 2]); d = V - skin.at(skin._c, s); X, Fd = skin.unit(skin.at(skin._X, s)), skin.unit(skin.at(skin._F, s)); az = np.degrees(np.arctan2((d * X).sum(1), (d * Fd).sum(1))); r = np.linalg.norm(d, axis=1); bulb = F_arm == 0
    back = bulb & (np.abs(np.abs(az) - 180) < .3) & (r > 1e-4); return s, r, bulb, back
def mark(ob):
    me = ob.data; V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3).astype(float); g = {x.index: x.name for x in ob.vertex_groups}; arm = np.zeros(len(V)); 
    get = lambda n: (lambda a: (me.attributes[n].data.foreach_get('value', a), a)[1])(np.empty(len(V), np.float32)).astype(float)
    s_line = get('s_line'); arm = np.where((s_line == 0), np.sign(V[:, 0]), 0); s, r, bulb, back = seams_skin(V, arm, s_line); bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); mouth = get('mouth'); n = 0
    neck = A(sorted(set(np.round(s_line[(s_line > .68)], 5)))); ring_s = neck[np.argmin(np.abs(neck - .755))]; low = A(sorted(set(np.round(s_line[(s_line > 0) & (s_line < .20)], 5)))); ring_b = low[np.argmin(np.abs(low - .175))]; ring_c = low[np.argmin(np.abs(low - .086))]
    M = np.stack([HX, FWD, HZ], 1); L = (V * np.c_[np.where(V[:, 0] < 0, -1, 1), np.ones((len(V), 2))] - WRI) @ M
    for e in bm.edges:
        a, b = (v.index for v in e.verts); q = False
        if bulb[a] and bulb[b]: q = (back[a] and back[b]) or all(abs(s_line[i] - ring_s) < 2e-5 for i in (a, b)) or all(abs(s_line[i] - ring_b) < 2e-5 and r[i] > .05 for i in (a, b)) or all(abs(s_line[i] - ring_c) < 2e-5 for i in (a, b))
        e.seam = bool(q); n += bool(q)
    # arm root: the ring where the arm leaves the bulb; then a line along the palm side to every finger tip
    armv = [v for v in bm.verts if not bulb[v.index]]; aset = {v.index for v in armv}
    for e in bm.edges:
        a, b = (v.index for v in e.verts)
        if a in aset and b in aset:
            f = [any(bulb[v.index] for v in fc.verts) for fc in e.link_faces]
            if any(f) and not all(f): e.seam = True; n += 1
    def path(start, goal):                                                                                   # shortest walk along edges, preferring the palm side
        import heapq
        D = {start: 0}; P = {}; h = [(0, start.index, start)]
        while h:
            d0, _, v = heapq.heappop(h)
            if v == goal: break
            if d0 > D[v]: continue
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in aset: continue
                z = (L[w.index][2] + L[v.index][2]) / 2; c = d0 + e.calc_length() * (1 + 40 * max(0, z + .010 - .03 * (L[w.index][0] < -.01)) / .02)
                if c < D.get(w, 1e9): D[w] = c; P[w] = (v, e); heapq.heappush(h, (c, w.index, w))
        v = goal
        while v != start: v, e = P[v]; e.seam = True
    for sd in (1, -1):
        side = [v for v in armv if V[v.index][0] * sd > 0]; near = lambda p: min(side, key=lambda v: np.linalg.norm(L[v.index] - A(p))); root = min((v for v in side if any(bulb[e.other_vert(v).index] for e in v.link_edges)), key=lambda v: V[v.index][2]); w = near((.0, 0, -.020)); path(root, w); palm = near((.040, 0, -.016)); path(w, palm)
        for tip in ((.1010, .0335, -.004), (.1115, 0, -.004), (.0950, -.0345, -.004), (.0440, .0640, -.0125)): path(palm, near(tip))
    bm.to_mesh(me); bm.free(); return n
def seam_props(ob):
    """Lathes: ring under the foot and one back line. Bean, pod: one line and the caps."""
    me = ob.data; bm = bmesh.new(); bm.from_mesh(me); n = ob.name; V = [v.co.copy() for v in bm.verts]
    c = props.LC if n == 'ladle' else (0, 0, 0)
    if n in ('bowl', 'ladle'):
        R = np.array([np.array(v) for v in V]); Q = R if n == 'bowl' else ((R - props.LC) @ props.rot('Y', props.LTILT)) / props.LS; r = np.hypot(Q[:, 0], Q[:, 1]); az = np.degrees(np.arctan2(Q[:, 0], -Q[:, 1])); back = np.abs(np.abs(az) - 180) < .5; rings = [k for k, (a, z) in enumerate(props.SEC)]; cut = [(r, z) for k in (((.0750, .0345), (.2845, props.LRIM), (.0620, .0540)) if n == 'ladle' else ((.050, .0405), (.1265, .0015), (.3192, props.RIM), (.0500, .0676))) for r, z in [min(props.LSEC if n == 'ladle' else props.SEC, key=lambda q: abs(q[0] - k[0]) + abs(q[1] - k[1]))]]
        for e in bm.edges:
            a, b = (v.index for v in e.verts); e.seam = bool(back[a] and back[b] and min(r[a], r[b]) > .046) or any(abs(r[a] - x) < 6e-4 and abs(r[b] - x) < 6e-4 and (abs(Q[a, 2] - z) < 4e-3 or z < .01) and (abs(Q[b, 2] - z) < 4e-3 or z < .01) for x, z in cut)
        bm.to_mesh(me)
    bm.free()
def all_parts(obs):
    """Unwraps every part; a part whose form did not change takes its layout from the cache (same input, same result)."""
    import hashlib, inspect
    d = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'blend', 'cache'); os.makedirs(d, exist_ok=True); src = open(os.path.abspath(__file__), 'rb').read()
    for n, ob in obs.items():
        if not ob.data.uv_layers: ob.data.uv_layers.new(name='UV')
        if n[:3] == 'eye' or n[:5] == 'glint': continue
        me = ob.data; co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); f = os.path.join(d, f'uv_{n}_{hashlib.sha1(co.tobytes() + vi.tobytes() + src).hexdigest()[:16]}.npy')
        if os.path.exists(f): me.uv_layers.active.data.foreach_set('uv', np.load(f)); continue
        if n == 'skin': mark(ob)
        elif n in ('bowl', 'ladle'): seam_props(ob)
        unwrap(ob); uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); np.save(f, uv)
def unwrap(ob, margin=.006):
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT')
    if ob.name in ('skin', 'bowl', 'ladle'): bpy.ops.uv.unwrap(method='MINIMUM_STRETCH', iterations=40, margin=.002)
    else: bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.01)
    bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin_method='FRACTION', margin=margin, shape_method='CONCAVE'); bpy.ops.object.mode_set(mode='OBJECT')
def stretch(ob):
    me = ob.data; n = len(me.polygons); V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); vi = np.empty(n * 4, np.int32); me.loops.foreach_get('vertex_index', vi); uv = np.empty(n * 8, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(n, 4, 2); P = V[vi.reshape(n, 4)]
    a3 = .5 * np.linalg.norm(np.cross(P[:, 2] - P[:, 0], P[:, 3] - P[:, 1]), axis=1); d = np.stack([uv[:, 2] - uv[:, 0], uv[:, 3] - uv[:, 1]], 1); a2 = .5 * (d[:, 0, 0] * d[:, 1, 1] - d[:, 0, 1] * d[:, 1, 0]); k = np.sqrt(np.abs(a2) / np.maximum(a3, 1e-12)); w = a3 / a3.sum(); m = (k * w).sum()
    return dict(cover=round(float(np.abs(a2).sum()), 3), flipped=int((a2 < 0).sum()), density_ratio=[round(float(np.quantile(k / m, q)), 2) for q in (.02, .5, .98)], texels_per_mm=round(float(m * 2048 / 180), 2))
if __name__ == '__main__':
    out = sys.argv[sys.argv.index('--') + 1]; os.makedirs(out, exist_ok=True); import time
    for n in ('skin', 'bowl', 'ladle', 'pod', 'bean', 'stub'):
        t = time.time(); ob = bpy.data.objects[n]; ob.data.uv_layers.new(name='UV') if not ob.data.uv_layers else None; print('seams', mark(ob)) if n == 'skin' else seam_props(ob); unwrap(ob); print('UV', n, stretch(ob), round(time.time() - t, 1), 's')
    bpy.ops.wm.save_as_mainfile(filepath=out + '/uv.blend', copy=True)
    ob = bpy.data.objects['skin']; bpy.context.view_layer.objects.active = ob; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.export_layout(filepath=out + '/skin.svg', mode='SVG', size=(1024, 1024), opacity=.2) if hasattr(bpy.ops.uv, 'export_layout') else None; bpy.ops.object.mode_set(mode='OBJECT')
