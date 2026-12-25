"""Neutral inspection: even white light, grey ground, no flattering angle. High resolution close-ups for judging form, joints and surface.
blender -b FILE --python closeup.py -- OUT job[,job] [size] [mode] [samples]      job = clip@frame:view or pose:view      mode = finished | clay | wire | bones | weights:BONE"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
# direction towards the camera, point looked at, height of the picture in toy heights
EYE = dict(shL_front=((.35, -1, .30), (.20, -.10, .33), .34), shL_side=((1, -.25, .25), (.22, -.08, .32), .34), shL_back=((.75, .85, .35), (.20, -.02, .33), .34), shL_top=((.45, -.45, 1.1), (.22, -.08, .32), .36),
           shR_front=((-.35, -1, .30), (-.18, -.14, .33), .34), shR_side=((-1, -.25, .25), (-.20, -.10, .32), .34), shR_back=((-.75, .85, .35), (-.20, -.02, .33), .34), shR_top=((-.45, -.45, 1.1), (-.20, -.12, .32), .36),
           haL_front=((.45, -1, .30), (.29, -.16, .28), .22), haL_side=((1, .1, .15), (.29, -.16, .27), .22), haL_top=((.4, -.4, 1), (.28, -.16, .29), .22), haR_front=((-.35, -1, .25), (-.17, -.26, .29), .22), haR_side=((-1, -.3, .2), (-.17, -.26, .29), .22), haR_top=((-.2, -.5, 1), (-.17, -.25, .30), .22),
           front=((0, -1, .12), (.05, 0, .47), 1.12), left=((1, 0, .12), (.05, 0, .47), 1.12), right=((-1, 0, .12), (.05, 0, .47), 1.12), back=((0, 1, .15), (.05, 0, .47), 1.12), hero=((-.42, -.90, .315), (.045, 0, .468), 1.12),
           rim=((.1, -1, .28), (.05, -.27, .28), .20), bowl=((-.3, -1, .10), (0, 0, .15), .66), soup=((-.15, -.55, 1), (0, -.03, .26), .72), soupmacro=((-.5, -.6, .55), (-.22, -.12, .27), .26), feet=((-.2, -1, .05), (0, -.05, .06), .36), under=((-.2, -.8, -.5), (0, 0, .05), .5), cup=((-.35, -.9, .35), (.33, -.03, .66), .30), stem=((-.4, -.9, .2), (.10, 0, .80), .50), face=((-.1, -1, .1), (0, -.2, .45), .36), podv=((-1, -.4, .25), (-.32, .10, .24), .36))
def light(s):
    w = s.world or bpy.data.worlds.new('w'); s.world = w; b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND'); b.inputs[0].default_value = (.62, .62, .62, 1); b.inputs[1].default_value = .75
    piv = bpy.data.objects.new('ins', None); s.collection.objects.link(piv)
    for loc, size, e in (((-1.6, -1.8, 2.2), 2.2, 42), ((2.0, -1.2, 1.4), 2.2, 20), ((.3, 1.9, 1.8), 1.8, 22)):
        l = bpy.data.lights.new('i', 'AREA'); l.size, l.energy = size, e; o = bpy.data.objects.new('i', l); s.collection.objects.link(o); o.location = loc; o.rotation_euler = (Vector((0, 0, .35)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); o.parent = piv
    me = bpy.data.meshes.new('floor'); me.from_pydata([(-4, -4, 0), (4, -4, 0), (4, 4, 0), (-4, 4, 0)], [], [(0, 1, 2, 3)]); f = bpy.data.objects.new('floor', me); s.collection.objects.link(f); m = bpy.data.materials.new('floor'); m.use_nodes = True; p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); p.inputs['Base Color'].default_value = (.42, .42, .42, 1); p.inputs['Roughness'].default_value = .9; me.materials.append(m)
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); s.collection.objects.link(c); s.camera = c; c.data.lens = 100; c.data.sensor_fit = 'VERTICAL'; c.data.sensor_height = 24; s.view_settings.view_transform = 'Khronos PBR Neutral'; s.view_settings.look = 'None'; return piv, c, f
def aim(piv, c, v, h=None):
    d, t, w = EYE[v]; d = Vector(d).normalized(); c.location = Vector(t) + d * ((h or w) * 100 / 24); c.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); c.data.clip_start = .02; piv.rotation_euler[2] = math.atan2(d.x, -d.y)
def flat(name, col, rough=.55, emit=False):
    m = bpy.data.materials.new(name); m.use_nodes = True; p = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Roughness'].default_value = rough; return m
def dress(mode, M=None):
    import lookdev
    if mode == 'finished': lookdev.assign(lookdev.materials(lookdev.EDITIONS['soak'])); return
    clay = flat('clay', (.56, .53, .49)); dark = flat('dark', (.24, .23, .22))
    for o in bpy.data.objects:
        if o.type != 'MESH' or o.name.startswith('WGT') or o.name == 'floor' or 'glint' in o.name: continue
        o.data.materials.clear(); o.data.materials.append(clay if not o.name.startswith('eye') else dark)
        if mode == 'wire' and o.name in ('skin', 'bowl', 'ladle', 'pod'):
            for k in o.modifiers:
                if k.type == 'SUBSURF': k.show_render = False
            w = o.copy(); w.data = o.data.copy(); w.name = 'WGT_wire_' + o.name; bpy.context.scene.collection.objects.link(w); w.data.materials.clear(); w.data.materials.append(flat('line', (.03, .05, .10), .9)); k = w.modifiers.new('wire', 'WIREFRAME'); k.thickness = .0011; k.use_even_offset = False
        if mode.startswith('weights') and o.name == 'skin':
            b = mode.split(':')[1]; g = o.vertex_groups[b].index; a = o.data.attributes.new('w', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.array([next((x.weight for x in v.groups if x.group == g), 0.) for v in o.data.vertices], np.float32)); m = bpy.data.materials.new('w'); m.use_nodes = True; nt = m.node_tree; p = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_name = 'w'; r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].color = (.03, .05, .35, 1); r.color_ramp.elements[1].color = (.9, .08, .03, 1); e = r.color_ramp.elements.new(.5); e.color = (.1, .6, .15, 1); nt.links.new(at.outputs['Fac'], r.inputs[0]); nt.links.new(r.outputs[0], p.inputs['Base Color']); o.data.materials.clear(); o.data.materials.append(m)
if __name__ == '__main__':
    import pose, lookdev, time
    a = sys.argv[sys.argv.index('--') + 1:]; out, jobs = a[0], a[1].split(','); size = int(a[2]) if len(a) > 2 else 900; mode = a[3] if len(a) > 3 else 'finished'; n = int(a[4]) if len(a) > 4 else 32; os.makedirs(out, exist_ok=True); s = bpy.context.scene; piv, cam, fl = light(s); t = pose.Toy(); dress(mode); lookdev.engine(s, 'cycles', n); s.render.resolution_x = s.render.resolution_y = size
    for q in jobs:
        p, v = q.split(':')
        if '@' in p: import anim; c, f = p.split('@'); anim.assign(t.arm, bpy.data.actions[c]); s.frame_set(int(f))
        else: t.arm.animation_data and setattr(t.arm.animation_data, 'action', None); t.neutral(); pose.POSES[p](t); t.arm.update_tag(); bpy.context.view_layer.update()
        aim(piv, cam, v); fl.hide_render = v == 'under'; s.render.filepath = os.path.join(out, f'{p.replace("@", "_")}_{v}_{mode.split(":")[-1]}.png'); k = time.time(); bpy.ops.render.render(write_still=True); print('SEEN', q, mode, round(time.time() - k, 1), 's')
