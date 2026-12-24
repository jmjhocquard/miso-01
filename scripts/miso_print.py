"""MISO / 01 - print maps. Each tampo layer is evaluated per texel as an exact signed distance
(rest pose, UV space) so corners stay sharp at macro range. Executed by miso_build.py."""


def raster_positions(ob, px, extra):
    """Per-texel rest position (toy heights) and interpolated coarse distance for a mesh's UV layout."""
    me = ob.data
    me.calc_loop_triangles()
    nt = len(me.loop_triangles)
    tl, tv = np.empty(nt * 3, np.int32), np.empty(nt * 3, np.int32)
    me.loop_triangles.foreach_get('loops', tl)
    me.loop_triangles.foreach_get('vertices', tv)
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers[0].data.foreach_get('uv', uv)
    T = uv.reshape(-1, 2)[tl].reshape(-1, 3, 2) * px - .5
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3) / S
    val = np.column_stack([co, extra(co)]).astype(np.float32)
    A3 = val[tv].reshape(-1, 3, val.shape[1])
    buf = np.full((px, px, val.shape[1]), np.nan, np.float32)
    lo = np.floor(T.min(1)).astype(int)
    ext = (np.ceil(T.max(1)) - lo).max(1).astype(int) + 1
    for w0, w in ((0, 4), (4, 8), (8, 16), (16, 40), (40, 160)):
        idx = np.nonzero((ext > w0) & (ext <= w))[0]
        gy, gx = np.meshgrid(np.arange(w), np.arange(w), indexing='ij')
        off = np.stack([gx.ravel(), gy.ravel()], 1)
        for ch in np.array_split(idx, max(1, len(idx) * w * w // 1500000)):
            if not len(ch):
                continue
            P = lo[ch][:, None] + off[None]
            a, b, c = (T[ch][:, k][:, None] for k in range(3))
            den = (b[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (c[..., 0] - a[..., 0]) * (b[..., 1] - a[..., 1])
            den = np.where(np.abs(den) < 1e-12, 1e-12, den)
            w1 = ((P[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (c[..., 0] - a[..., 0]) * (P[..., 1] - a[..., 1])) / den
            w2 = ((b[..., 0] - a[..., 0]) * (P[..., 1] - a[..., 1]) - (P[..., 0] - a[..., 0]) * (b[..., 1] - a[..., 1])) / den
            wa = 1 - w1 - w2
            ok = (w1 > -.02) & (w2 > -.02) & (wa > -.02) & (P >= 0).all(-1) & (P < px).all(-1)
            t, k = np.nonzero(ok)
            W3 = np.stack([wa[t, k], w1[t, k], w2[t, k]], 1)
            q = P[t, k]
            buf[q[:, 1], q[:, 0]] = np.einsum('ij,ijk->ik', W3, A3[ch][t])
    return buf


def write_image(name, px_w, px_h, chans):
    img, old = bpy.data.images.new(name + '_new', px_w, px_h, is_data=True), bpy.data.images.get(name)
    if old:                                                 # swap the material placeholder for the real map
        old.user_remap(img)
        bpy.data.images.remove(old)
    img.name = name
    out = np.ones((px_h, px_w, 4), np.float32)
    for i in range(3):
        out[..., i] = np.clip(.5 + chans[min(i, len(chans) - 1)] / (2 * PR), 0, 1)
    img.colorspace_settings.name = 'Non-Color'
    img.pixels.foreach_set(out.ravel())
    os.makedirs(os.path.join(ROOT, 'blender', 'textures'), exist_ok=True)
    img.filepath_raw = os.path.join(ROOT, 'blender', 'textures', name + '.png')
    img.file_format = 'PNG'
    img.save()
    img.pack()


def print_map(ob, name, fns, px=2048):
    me = ob.data
    uv = np.empty(len(me.loops) * 2, np.float32)
    me.uv_layers[0].data.foreach_get('uv', uv)
    key = hashlib.sha1(uv.tobytes() + repr([sorted(dep_key(f).items()) for f in fns]).encode() + str(px).encode() + b'v2').hexdigest()[:16]
    fn = os.path.join(CACHE, f'{name}_{key}.npz')
    if os.path.exists(fn):
        chans = list(np.load(fn)['c'])
    else:
        buf = raster_positions(ob, px, lambda p: np.column_stack([f(p) for f in fns]))
        for _ in range(8):                                  # bleed past island borders
            bad = np.isnan(buf[..., 0])
            acc, cnt = np.zeros_like(buf), np.zeros(bad.shape, np.float32)
            for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
                n = np.roll(buf, (dy, dx), (0, 1))
                g = ~np.isnan(n[..., 0])
                acc[g] += n[g]
                cnt[g] += 1
            m = bad & (cnt > 0)
            buf[m] = acc[m] / cnt[m][:, None]
        chans = []
        for i, f in enumerate(fns):
            d = np.nan_to_num(buf[..., 3 + i], nan=1.0)
            m = np.abs(d) < .020
            pts = buf[m][:, :3].astype(float)
            if len(pts):
                with ThreadPoolExecutor(6) as ex:
                    d[m] = np.concatenate(list(ex.map(f, np.array_split(pts, max(1, len(pts) // 60000)))))
            chans.append(np.clip(d, -PR, PR).astype(np.float32))
        np.savez_compressed(fn, c=np.stack(chans))
    write_image(name, px, px, chans)


_t = time.time()
print_map(PARTS['head'][0], 'PRINT_Head', [G.m_swash, G.m_grains], 3072)
print_map(PARTS['body'][0], 'PRINT_Body', [G.m_glyph], 2048)
print_map(PARTS['footR'][0], 'PRINT_Heel', [G.m_heel], 1536)
print_map(PARTS['eyeL'][0], 'PRINT_Eye', [G.m_iris, G.m_pupil, G.m_dot], 1024)
print_map(PARTS['lidL'][0], 'PRINT_Lash', [G.m_lash], 1536)
print_map(PARTS['bean'][0], 'PRINT_Bean', [G.m_hilum], 1024)
print('PRINT seconds', round(time.time() - _t, 1))
