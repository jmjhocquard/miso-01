"""Clay and wire views of a cage: blender -b --factory-startup --python look.py -- OUT view[,view] [levels]"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
VIEWS = dict(tq=((-.55, -.80, .22), (0, 0, .52), 1.25), front=((0, -1, .10), (0, 0, .52), 1.25), side=((1, -.05, .05), (0, 0, .52), 1.25), back=((.4, .9, .2), (0, 0, .52), 1.25), face=((-.10, -1, .06), (.0, -.2, .41), .36), eye=((.25, -1, .10), (.105, -.19, .432), .17), hand=((.5, -.3, .9), (.197, -.262, .312), .15), palm=((.3, -.5, -.9), (.197, -.262, .312), .15), feet=((-.25, -1, .22), (0, -.05, .06), .42), under=((0, -.5, -1), (0, 0, .02), .5), ladle=((-.35, -1, .7), (.33, -.05, .70), .32), pod=((-1, -.25, .3), (-.30, .16, .25), .34), arm=((.35, -1, .35), (.22, -.12, .35), .36), armside=((1, -.35, .3), (.22, -.12, .35), .36), armback=((.8, .8, .3), (.24, -.08, .35), .36), armtop=((.5, -.4, 1), (.24, -.13, .35), .36))
def mesh(name, V, Q, col=None):
    me = bpy.data.meshes.new(name); me.from_pydata(V.tolist(), [], Q.tolist()); me.shade_smooth(); o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o); return o
def stage(size=900):
    s = bpy.context.scene; r = s.render; r.engine = 'BLENDER_WORKBENCH'; r.resolution_x = r.resolution_y = size; s.view_settings.view_transform = 'Standard'; d = s.display.shading; d.light = 'MATCAP' if False else 'STUDIO'; d.show_cavity = True; d.cavity_type = 'BOTH'; d.color_type = 'OBJECT'; d.show_shadows = False; s.display.render_aa = '16'; s.world = bpy.data.worlds.new('w'); s.world.color = (.86, .84, .80)
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); c.data.type = 'ORTHO'; s.collection.objects.link(c); s.camera = c; return s, c
def shoot(s, c, v, path):
    d, t, w = VIEWS[v]; d = Vector(d).normalized(); c.data.ortho_scale = w; c.location = Vector(t) + d * 3; c.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); s.render.filepath = path; bpy.ops.render.render(write_still=True)
if __name__ == '__main__':
    import skin
    out, views = sys.argv[sys.argv.index('--') + 1:][:2]; os.makedirs(out, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); V, Q, F = skin.build(); q = skin.quality(V, Q); print('SKIN', q); s, c = stage(); o = mesh('skin', V, Q); o.color = (.90, .84, .72, 1); m = o.modifiers.new('sub', 'SUBSURF'); m.render_levels = m.levels = 2
    if '--props' in sys.argv:
        import props; COL = dict(bowl=(.62, .17, .09), broth=(.80, .52, .12), ladle=(.80, .52, .12), lash=(.70, .55, .28), stub=(.80, .52, .12), bean=(.84, .70, .42), pod=(.40, .55, .20))
        for n, (PV, PQ, PF) in props.all_props().items(): x = mesh(n, PV, PQ); x.color = (*COL[n], 1); k = x.modifiers.new('sub', 'SUBSURF'); k.levels = k.render_levels = 2; pq = skin.quality(PV, PQ); print('PART', n, {a: pq[a] for a in ('verts', 'quads', 'regular', 'border', 'nonmanifold', 'flipped', 'angle')})
    for sd, e in skin.EYES.items(): bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=skin.ER, location=e.c); b = bpy.context.object; b.data.shade_smooth(); b.color = (.25, .22, .2, 1)
    w = mesh('wire', V, Q); w.color = (.10, .16, .30, 1); wm = w.modifiers.new('sub', 'SUBSURF'); wm.levels = wm.render_levels = 1; 
    w.modifiers.remove(wm); n = w.modifiers.new('wire', 'WIREFRAME'); n.thickness = .0011; n.use_even_offset = False; w.hide_render = True
    for v in views.split(','):
        shoot(s, c, v, os.path.join(out, v + '_clay.png')); w.hide_render = False; shoot(s, c, v, os.path.join(out, v + '_wire.png')); w.hide_render = True
