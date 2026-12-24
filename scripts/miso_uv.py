"""MISO / 01 - UV layout. Every casting is cut like its mould: two shells split on a parting
plane, unwrapped and packed. Executed by miso_build.py, cached per mesh."""


def uv_part(ob, axis, off=0.0, force_smart=False, extra=None):
    me = ob.data
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    key = hashlib.sha1(co.tobytes() + f'{axis}{off}{force_smart}{extra is not None}v5'.encode()).hexdigest()[:16]
    fn = os.path.join(CACHE, f'uv_{ob.name}_{key}.npy')
    if not me.uv_layers:
        me.uv_layers.new(name='UVMap')
    if os.path.exists(fn):
        me.uv_layers[0].data.foreach_set('uv', np.load(fn))
        return
    bpy.ops.object.select_all(action='DESELECT')
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    if not force_smart:
        fc = np.empty(len(me.polygons) * 3, np.float32)
        me.polygons.foreach_get('center', fc)
        side = (fc.reshape(-1, 3)[:, axis] > off * S).astype(int)
        if extra is not None:
            lab = extra(fc.reshape(-1, 3) / S)
            side = np.where(lab > 0, lab + 1, side)
        side = side.tolist()
        bm = bmesh.new()
        bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        for e in bm.edges:
            f = e.link_faces
            e.seam = len(f) == 2 and side[f[0].index] != side[f[1].index]
        bm.to_mesh(me)
        bm.free()
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='SELECT')
    if force_smart:
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.004)
    else:
        bpy.ops.uv.unwrap(method='ANGLE_BASED', margin=.004)
        bpy.ops.uv.select_all(action='SELECT')
        bpy.ops.uv.average_islands_scale()
        bpy.ops.uv.pack_islands(margin=.006, rotate=False)
    bpy.ops.object.mode_set(mode='OBJECT')
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers[0].data.foreach_get('uv', uv)
    np.save(fn, uv)


import bmesh
_t = time.time()


def stalk_label(p):
    """The stalk is its own pair of shells, parted along its centreline (0 = not stalk, 1 front, 2 back)."""
    dc, tc = G.polyline(p, crest_c)
    cy = np.interp(tc, cum, np.asarray(crest_c)[:, 1])
    return np.where((dc < .060) & (tc > cum[24]), 1 + (p[:, 1] > cy), 0)


uv_part(PARTS['head'][0], 1, .030, extra=stalk_label)
uv_part(PARTS['body'][0], 1, -.010)
for s in 'LR':
    uv_part(PARTS['arm' + s][0], 1, -.020)
    uv_part(PARTS['pod' + s][0], 1, .008)
    uv_part(PARTS['calyx' + s][0], 1, .026)
    uv_part(PARTS['foot' + s][0], 2, .026)
    uv_part(PARTS['sole' + s][0], 2, .014)
for k in ('lid', 'lowlid'):
    uv_part(PARTS[k + 'L'][0], 1, 0, True)
    a_ = PARTS[k + 'L'][0].data                                # same casting, same layout
    uv_ = np.empty(len(a_.loops) * 2, np.float32)
    a_.uv_layers[0].data.foreach_get('uv', uv_)
    PARTS[k + 'R'][0].data.uv_layers.new(name='UVMap').data.foreach_set('uv', uv_)
for k in ('bowl', 'collar', 'hoop', 'mouth'):
    uv_part(PARTS[k][0], 1, 0, True)
uv_part(PARTS['bean'][0], 1, float(G.BEAN_C[1]))
bpy.ops.object.select_all(action='DESELECT')
print('UV seconds', round(time.time() - _t, 1))
