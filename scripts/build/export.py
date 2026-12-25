"""Web source files of MISO v3: one skinned GLB without pictures, and its maps.
blender -b scripts/blend/miso_v3.blend --python scripts/build/export.py -- OUTDIR [glb,maps]
The colour of the master is a mix of named edition colours. Baking it with red, green and blue in place of three of those names gives the share of
each name in every texel. The site multiplies the shares with any edition, so a colour variant costs no download. Never saves the master."""
import sys, os, math, time, json
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy, numpy as np
import textures, lookdev
R, G, B, K, W = '#FF0000', '#00FF00', '#0000FF', '#000000', '#FFFFFF'
SHARES = dict(bowl=('inside', 'clay'), ladle=('clay',), stub=('clay',), lash=('warm',), garnish=('leek', 'wakame'), pod=('pod_warm',), bean=('warm', 'hilum'), eye_L=('iris_light',))
CELL = dict(bowl=(0, 0, 8), ladle=(8, 0, 8), garnish=(0, 8, 8), pod=(8, 8, 4), bean=(12, 8, 4), eye_L=(8, 12, 4), stub=(12, 12, 2), lash=(14, 12, 2))    # place in the shared sheet, in sixteenths
CELL['eye_R'] = CELL['eye_L']
LEVEL = dict(skin=1, bowl=1, pod=1, garnish=0)
def eye_uv(ob):
    """Flat map around the line of sight: 30 degrees reach the border."""
    import skin
    me = ob.data; e = skin.EYES[1 if ob.name[-1] == 'L' else -1]; V = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', V); d = (V.reshape(-1, 3) - e.c) / skin.ER; t = np.degrees(np.arccos(np.clip(-d[:, 1], -1, 1))) / 30; a = np.arctan2(d[:, 0], d[:, 2]); uv = np.stack([np.sin(a), np.cos(a)], 1) * np.minimum(t, 1)[:, None] * .48 + .5
    vi = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi); me.uv_layers.active.data.foreach_set('uv', uv[vi].astype(np.float32).ravel())
def share_bake(ob, names, size, mark=None, all_=None):
    """Share of up to three named colours in every texel of a part."""
    E = {k: K for k in lookdev.EDITIONS['soak']}; E.update(dict(zip(names, (R, G, B)))); E = all_ or E; M = lookdev.materials(E); mats = M['eye'] if ob.name.startswith('eye') else [M[ob.name]]; me = ob.data; idx = [p.material_index for p in me.polygons]
    s = textures.gpu(); s.cycles.samples = 1; s.render.bake.margin = max(4, size // 128); s.render.bake.margin_type = 'EXTEND'; im = bpy.data.images.new('b', size, size, alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'
    for m in mats:
        t = m.node_tree; b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); e = t.nodes.new('ShaderNodeEmission'); src = b.inputs['Base Color']; src.is_linked and t.links.new(src.links[0].from_socket, e.inputs[0]); src.is_linked or setattr(e.inputs[0], 'default_value', src.default_value); t.links.new(e.outputs[0], next(n for n in t.nodes if n.type == 'OUTPUT_MATERIAL').inputs[0])
        if mark is not None:
            for n in t.nodes:
                if n.type == 'TEX_IMAGE': n.image = flat(mark)
        i = t.nodes.new('ShaderNodeTexImage'); i.image = im; t.nodes.active = i
    me.materials.clear(); [me.materials.append(m) for m in mats]; me.polygons.foreach_set('material_index', idx); return run_bake(ob, im, 'EMIT', size)
def mud(ob, size):
    """What the material darkens by itself, whatever its colours: the pool of thick glaze above the foot, the pressed seal. The shares are freed from it and the sheet carries it with the open sky."""
    E = {k: W for k in lookdev.EDITIONS['soak']}; return share_bake(ob, (), size, all_=E).mean(2)
def flat(v):
    im = bpy.data.images.new('flat', 4, 4, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; im.pixels.foreach_set(np.full(64, v, np.float32)); return im
def run_bake(ob, im, kind, size, level=2):
    keep = {m.name: (m.show_render, m.render_levels if m.type == 'SUBSURF' else 0) for m in ob.modifiers}
    for m in ob.modifiers:
        if m.type == 'ARMATURE': m.show_render = False
        else: m.render_levels = level
    hid = {o.name: o.hide_render for o in bpy.data.objects}
    for o in bpy.data.objects: o.hide_render = o is not ob
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.bake(type=kind, use_clear=True); px = np.empty(size * size * 4, np.float32); im.pixels.foreach_get(px); bpy.data.images.remove(im)
    for m in ob.modifiers:
        m.show_render = keep[m.name][0]
        if m.type == 'SUBSURF': m.render_levels = keep[m.name][1]
    for o in bpy.data.objects: o.hide_render = hid[o.name]
    return px.reshape(size, size, 4)[..., :3].copy()
def shade_bake(ob, size, reach):
    """Open sky seen by the part alone, in its rest pose: folds, gaps between fingers, the inside of the cup."""
    s = textures.gpu(); s.cycles.samples = 256; s.render.bake.margin = max(4, size // 128); w = s.world or bpy.data.worlds.new('w'); s.world = w; w.light_settings.distance = reach; im = bpy.data.images.new('b', size, size, alpha=True, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; m = bpy.data.materials.new('ao'); i = m.node_tree.nodes.new('ShaderNodeTexImage'); i.image = im; m.node_tree.nodes.active = i
    idx = [p.material_index for p in ob.data.polygons]; ob.data.materials.clear(); [ob.data.materials.append(m) for _ in range(max(idx) + 1)]; ob.data.polygons.foreach_set('material_index', idx); return run_bake(ob, im, 'AO', size)[..., 0]
def shrink(a, k):
    h, w = a.shape[:2]; return a.reshape(h // k, k, w // k, k, -1).mean((1, 3)).reshape((h // k, w // k) + a.shape[2:])
def maps(out, size=2048):
    ob = bpy.data.objects['skin']; t0 = time.time(); tone = share_bake(ob, ('warm',), size // 2, 0.); tone[..., 1] = share_bake(ob, ('lacquer',), size // 2, 1.)[..., 0] / .22; tone[..., 2] = blur(shade_bake(ob, size // 2, .12))
    im = bpy.data.images.load(os.path.join(textures.__file__ and lookdev.TEX, 'skin_mark.png')); im.colorspace_settings.name = 'Non-Color'; px = np.empty(im.size[0] * im.size[1] * 4, np.float32); im.pixels.foreach_get(px); d = px.reshape(im.size[1], im.size[0], 4)[..., 0]; 
    full = np.clip((d - .5) * .064 / RANGE + .5, 0, 1)
    for name, k in (('', 1), ('_small', 2)): textures.save(os.path.join(out, f'mark{name}.png'), shrink(full, k) if k > 1 else full); textures.save(os.path.join(out, f'tone{name}.png'), shrink(tone, k) if k > 1 else tone)
    sheet = np.zeros((size, size, 3), np.float32); sheet[..., 2] = 1
    for n, names in SHARES.items():
        x, y, w = (c * size // 16 for c in CELL[n]); o = bpy.data.objects[n]; a = share_bake(o, names, w); d = mud(o, w); a[..., :2] /= np.maximum(d, .08)[..., None]; a = np.clip(a, 0, 1); a[..., 2] = blur(blur(shade_bake(o, w, .12))) * d; sheet[y:y + w, x:x + w] = a
    textures.save(os.path.join(out, 'props.png'), sheet); textures.save(os.path.join(out, 'props_small.png'), shrink(sheet, 2)); print('EXPORT maps', round(time.time() - t0, 1), 's')
def colours(out, size=2048):
    """Finished colours of the first edition, for the model that people download: it must look right in any program, without the shader of the site."""
    t0 = time.time(); E = lookdev.EDITIONS['soak']; srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.maximum(a, .0031308) ** (1 / 2.4) - .055); sheet = np.ones((size, size, 3), np.float32) * .5
    textures.save(os.path.join(out, 'colour_skin.png'), srgb(np.clip(share_bake(bpy.data.objects['skin'], (), size, all_=E), 0, 1)))
    for n in SHARES: x, y, w = (c * size // 16 for c in CELL[n]); sheet[y:y + w, x:x + w] = srgb(np.clip(share_bake(bpy.data.objects[n], (), w, all_=E), 0, 1))
    textures.save(os.path.join(out, 'colour_props.png'), sheet); print('EXPORT colours', round(time.time() - t0, 1), 's')
RANGE = .024
def blur(a):
    k = np.array([.25, .5, .25], np.float32)
    for ax in (0, 1): p = np.pad(a, [(1, 1) if i == ax else (0, 0) for i in (0, 1)], mode='edge'); a = sum(k[i] * np.take(p, range(i, i + a.shape[ax]), ax) for i in range(3))
    return a
def into_sheet():
    """Moves the layout of every part into its place in the shared sheet."""
    for n, (x, y, w) in CELL.items():
        me = bpy.data.objects[n].data; uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get('uv', uv); uv = uv.reshape(-1, 2) * (w / 16) + (x / 16, y / 16); me.uv_layers.active.data.foreach_set('uv', uv.astype(np.float32).ravel())
def glb(out):
    into_sheet(); arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); obs = [o for o in bpy.data.objects if o.type == 'MESH' and any(m.type == 'ARMATURE' for m in o.modifiers)]; bpy.ops.object.select_all(action='DESELECT'); plain = {}
    me = bpy.data.objects['skin'].data; ink = np.empty(len(me.vertices), np.float32); me.attributes['edge_ink'].data.foreach_get('value', ink); mouth = np.empty_like(ink); me.attributes['mouth'].data.foreach_get('value', mouth); c = me.color_attributes.new('Col', 'FLOAT_COLOR', 'POINT'); c.data.foreach_set('color', np.stack([ink, mouth, ink * 0, ink * 0 + 1], 1).ravel()); me.color_attributes.active_color = c
    for m in list(bpy.data.materials):
        if m.name.startswith('MISO '): m.name = 'was ' + m.name                                               # the bakes leave materials of the same name behind
    for o in obs + [arm]: o.hide_set(False); o.hide_viewport = False; o.select_set(True)
    for o in obs:
        names = ['eye_white', 'iris', 'pupil'] if o.name.startswith('eye') else [o.name.rstrip('LR').rstrip('_') if o.name.startswith('glint') else o.name]; idx = [p.material_index for p in o.data.polygons]; o.data.materials.clear()
        for n in names: plain.setdefault(n, None) or plain.__setitem__(n, bpy.data.materials.new('MISO ' + n)); o.data.materials.append(plain[n])
        o.data.polygons.foreach_set('material_index', idx)
        for a in [a.name for a in o.data.attributes if a.name in ('rest', 'local', 'inside', 'ax', 'ay', 's_line', 'arm_s', 'edge_ink', 'mouth', 'hilum', 'bare', 'dw', 'db', 'green', 'dark', 'piece_kind')]: o.data.attributes.remove(o.data.attributes[a])
        for m in o.modifiers:
            if m.type == 'SUBSURF': m.levels = m.render_levels = LEVEL.get(o.name, 0); m.show_viewport = m.levels > 0
    bpy.context.view_layer.objects.active = arm; f = os.path.join(out, 'miso_raw.glb')
    bpy.ops.export_scene.gltf(filepath=f, export_format='GLB', use_selection=True, export_yup=True, export_apply=True, export_animations=True, export_animation_mode='ACTIONS', export_force_sampling=True, export_def_bones=True, export_hierarchy_flatten_bones=False, export_anim_slide_to_zero=True, export_optimize_animation_size=False, export_influence_nb=4, export_morph=False, export_normals=True, export_tangents=False, export_texcoords=True, export_attributes=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_active_vertex_color_when_no_material=True)
    print('EXPORT glb', os.path.getsize(f) // 1000, 'KB', len(obs), 'parts')
def proof(out):
    """Positions of a few vertices of every part in Blender, for the comparison in the browser and in Node."""
    s = bpy.context.scene; arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); import anim; ref = {}
    for ac in bpy.data.actions:
        if not ac.name in anim.clips.CLIPS: continue
        anim.assign(arm, ac); n = int(ac.frame_end); ref[ac.name] = {}
        for f in (0, n // 3, n // 2, n * 3 // 4):
            s.frame_set(f); bpy.context.view_layer.update(); ref[ac.name][f] = {b.name: [round(x, 6) for r in (arm.matrix_world @ b.matrix @ b.bone.matrix_local.inverted()) for x in r] for b in arm.pose.bones if b.bone.use_deform}
    json.dump(ref, open(os.path.join(out, 'proof.json'), 'w')); print('EXPORT proof', {k: list(v) for k, v in ref.items()})
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; os.makedirs(out, exist_ok=True); what = a[1].split(',') if len(a) > 1 else ['proof', 'maps', 'glb']
    for o in ('eye_L', 'eye_R'): eye_uv(bpy.data.objects[o])
    for w in what: globals()[w](out)
