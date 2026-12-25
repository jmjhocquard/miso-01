"""Builds the toy: cages, weights, rig, eyes, provisional paint. blender -b --factory-startup --python scripts/build/build.py -- OUT.blend"""
import sys, os, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
import skin, props, rig
from skin import A
lin = lambda h: tuple(((c / 12.92) if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))) + (1,)
PAL = dict(cream='#EDE1C6', red='#E04E1A', lacquer='#A5311A', amber='#E39B1C', pod='#6A8F2F', ink='#241A14', ivory='#F6F0E2', cord='#C9A24B', soy='#D9B26A', hilum='#3A2418', iris='#B4641C', mouth='#5A1E14')
def mesh(name, V, Q, F=None, keep=()):
    me = bpy.data.meshes.new(name); me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel()); me.loops.add(Q.size); me.loops.foreach_set('vertex_index', Q.ravel().astype(np.int32)); me.polygons.add(len(Q)); me.polygons.foreach_set('loop_start', np.arange(0, Q.size, 4, dtype=np.int32)); me.update(calc_edges=True); me.validate(); me.shade_smooth()
    for k in keep: me.attributes.new(k, 'FLOAT', 'POINT').data.foreach_set('value', F[k].astype(np.float32))
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def simple(name, col, rough, coat=0.0):
    m = bpy.data.materials.new(name); b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = lin(PAL[col]); b.inputs['Roughness'].default_value = rough; b.inputs['Coat Weight'].default_value = coat; return m, b
def paint_material():
    """Red mark evaluated per pixel from the coordinates of the form, so its edge stays sharp at any distance."""
    m, b = simple('skin', 'cream', .45); t = m.node_tree; N = t.nodes.new; L = t.links.new
    def attr(n): a = N('ShaderNodeAttribute'); a.attribute_name = n; return a.outputs['Fac']
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'textures', 'skin_mark.png'); im = N('ShaderNodeTexImage'); im.interpolation = 'Cubic'
    if os.path.exists(path): im.image = bpy.data.images.load(path); im.image.colorspace_settings.name = 'Non-Color'
    r = N('ShaderNodeMapRange'); L(im.outputs[0], r.inputs[0]); r.inputs[1].default_value, r.inputs[2].default_value = .489, .511; k = r.outputs[0]              # distance to the edge, cut in the shader: sharp at any size
    def mix(f, a, c): x = N('ShaderNodeMix'); x.data_type = 'RGBA'; L(f, x.inputs['Factor']); (L(a, x.inputs[6]) if not isinstance(a, tuple) else setattr(x.inputs[6], 'default_value', a)); x.inputs[7].default_value = c; return x.outputs[2]
    c = mix(k, lin(PAL['cream']), lin(PAL['red'])); c = mix(attr('edge_ink'), c, lin(PAL['ink'])); c = mix(attr('mouth'), c, lin(PAL['mouth'])); L(c, b.inputs['Base Color']); return m
def eyeball(S, sd):
    """Sphere with rings on the edges of pupil and iris; its pole is the line of sight."""
    e = skin.EYES[sd]; r = skin.ER; n = 32; c = skin.Cage(); a = skin.TAU * np.arange(n) / n; ring = None; col = []
    st = [3.0, 6.0, 10.8, 11.4, 14, 17.5, 21.0, 21.7, 25, 30, 36, 46, 60, 80, 105, 130, 152, 168]
    for t in np.radians(st):
        new = c.add(e.c + r * np.c_[np.sin(t) * np.cos(a), np.full(n, -np.cos(t)), np.sin(t) * np.sin(a)])
        if ring is not None: c.band(new, ring)
        else: first = new
        ring = new
    c.cap(first, 8); c.cap(ring[::-1], 8); V, Q = A(c.v), A(c.q); o = mesh('eye_' + S, V, Q); mats = [simple('eye_white', 'ivory', .12, .6)[0] if S == 'L' else bpy.data.materials['eye_white'], simple('iris', 'iris', .10, .8)[0] if S == 'L' else bpy.data.materials['iris'], simple('pupil', 'ink', .06, 1.0)[0] if S == 'L' else bpy.data.materials['pupil']]
    for m in mats: o.data.materials.append(m)
    th = np.degrees(np.arccos(np.clip(-(V[Q].mean(1) - e.c)[:, 1] / r, -1, 1))); idx = np.where(th < 11.1, 2, np.where(th < 21.3, 1, 0)); o.data.polygons.foreach_set('material_index', idx.astype(np.int32)); return o
def glint(S, sd):
    """The light in the eye: a small lens of white just above the ball. It belongs to the socket, so it stays while the iris moves, and the lid covers it."""
    e = skin.EYES[sd]; c = skin.Cage(); n = 12; ph = skin.TAU * np.arange(n) / n; a0, b0, ra, rb = .0055 + (.0015 if sd < 0 else 0), .0030, .0062, .0050; ring = c.add(e.ball(a0 + ra * np.cos(ph), b0 + rb * np.sin(ph), skin.ER + .0009)); mid = c.add(e.ball(a0 + ra * .55 * np.cos(ph), b0 + rb * .55 * np.sin(ph), skin.ER + .0012)); c.band(ring, mid); c.cap(mid, 3, P=lambda p, x, y: e.c + unit_(p - e.c) * (skin.ER + .0013)); o = mesh('glint_' + S, A(c.v), A(c.q))
    m = bpy.data.materials.get('glint') or simple('glint', 'ivory', .3)[0]; b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Emission Color'].default_value = (1, .97, .92, 1); b.inputs['Emission Strength'].default_value = 1.; o.data.materials.append(m); return o
def waves(o, V, arm):
    """The standing waves of the broth as shape keys, moved by the properties m1c to m6s of its control."""
    o.shape_key_add(name='still', from_mix=False)
    for m in range(1, props.MODES + 1):
        for part in 'cs':
            k = o.shape_key_add(name=f'm{m}{part}', from_mix=False); k.data.foreach_set('co', (V + props.slosh_key(V, m, part) * .03).astype(np.float32).ravel()); k.slider_min, k.slider_max = -1, 1; d = k.driver_add('value').driver; d.type = 'SCRIPTED'; v = d.variables.new(); v.name = 'a'; v.targets[0].id = arm; v.targets[0].data_path = f'pose.bones["CTRL_broth"]["m{m}{part}"]'; d.expression = 'a/.03'
unit_ = lambda v: v / np.linalg.norm(v)
def build():
    s = bpy.context.scene; s.render.fps = 24; V, Q, F = skin.build(); arm = rig.build_armature(s); rig.constrain(arm); print('rest deviation of the elbows', rig.set_poles(arm)); rig.finish(arm); obs = {}
    W = rig.skin_weights(V, F); F['edge_ink'] = np.where((F['edge'] > 0) & (F['lid_up'] > 0), 1., np.where(F['lipline'] > 0, .8, 0)); F['s_line'] = np.where(F['arm'] != 0, 0, F['s_line']); F['arm_s'] = np.where(F['digit'] > 0, skin.UL + skin.FL + .07, F['arm_s'])
    o = mesh('skin', V, Q, F, ('ax', 'ay', 's_line', 'arm_s', 'edge_ink', 'mouth')); rig.bind(o, arm, W); o.data.materials.append(paint_material()); obs['skin'] = o
    look = dict(bowl=('lacquer', .16, .5), broth=('amber', .06, 0), garnish=('ivory', .4, 0), ladle=('amber', .14, .4), stub=('amber', .14, .4), lash=('cord', .8, 0), bean=('soy', .4, 0), pod=('pod', .6, 0), drops=('amber', .06, 0))
    for n, (PV, PQ, PF) in props.all_props().items():
        o = mesh(n, PV, PQ, PF, {'bean': ('hilum',), 'garnish': ('green', 'dark', 'piece_kind'), 'broth': ('dw', 'db')}.get(n, ())); n == 'broth' and waves(o, PV, arm); rig.bind(o, arm, rig.prop_weights(n, PV, PF)); m, b = simple(n, *look[n]); o.data.materials.append(m); obs[n] = o
        if n == 'bean': t = m.node_tree; at = t.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'hilum'; x = t.nodes.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.inputs[6].default_value = lin(PAL['soy']); x.inputs[7].default_value = lin(PAL['hilum']); t.links.new(at.outputs['Fac'], x.inputs['Factor']); t.links.new(x.outputs[2], b.inputs['Base Color'])
    for S, sd in rig.SIDES: o = eyeball(S, sd); rig.bind(o, arm, {'DEF_eye_' + S: np.ones(len(o.data.vertices))}); obs['eye_' + S] = o; o = glint(S, sd); rig.bind(o, arm, {'DEF_socket_' + S: np.ones(len(o.data.vertices))}); obs['glint_' + S] = o
    import uv; uv.all_parts(obs)
    import lookdev; lookdev.coordinates(obs)
    for o in obs.values(): m = o.modifiers.new('Subdivision', 'SUBSURF'); m.levels, m.render_levels = 1, 2
    return arm, obs
if __name__ == '__main__':
    import cProfile, pstats; pr = cProfile.Profile(); pr.enable(); t = time.time(); bpy.ops.wm.read_factory_settings(use_empty=True); arm, obs = build(); p = sys.argv[sys.argv.index('--') + 1]; os.makedirs(os.path.dirname(p), exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=p, compress=True); print('BUILT', len(obs), 'meshes', sum(len(o.data.polygons) for o in obs.values()), 'quads', len(arm.data.bones), 'bones', sum(b.use_deform for b in arm.data.bones), 'deform', round(time.time() - t, 1), 's'); pr.disable(); '--profile' in sys.argv and pstats.Stats(pr).sort_stats('tottime').print_stats(9)
