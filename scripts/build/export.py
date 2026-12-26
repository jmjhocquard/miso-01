"""Raw files for the page: the character without pictures, and every bowl with its own relief.
blender -b scripts/blend/miso.blend --python scripts/build/export.py -- ABSOLUTE_OUTDIR"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'anim')]
import bpy, numpy as np
import model, rig
from form import A
OUT = sys.argv[sys.argv.index('--') + 1]; os.makedirs(OUT, exist_ok=True); LEVEL = dict(skin=1)
def write(name, obs):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in obs]; bpy.context.view_layer.objects.active = obs[0]; f = os.path.join(OUT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=f, export_format='GLB', use_selection=True, export_yup=True, export_apply=True, export_animations=False, export_def_bones=False, export_influence_nb=4, export_morph=False, export_normals=True, export_tangents=False, export_texcoords=True, export_attributes=False, export_vertex_color='ACTIVE', export_materials='EXPORT', export_image_format='NONE', export_skins=True, export_all_influences=False, export_rest_position_armature=True); print('EXPORT', name, os.path.getsize(f) // 1000, 'KB')
def strip(o, mat):
    for a in [a.name for a in o.data.attributes if a.name in ('rest', 'in_mouth', 'lipline')]: o.data.attributes.remove(o.data.attributes[a])
    if o.name in ('skin', 'glint', 'sip'):
        for a in [a.name for a in o.data.color_attributes]: o.data.color_attributes.remove(o.data.color_attributes[a])
    else: o.data.color_attributes.active_color = o.data.color_attributes['Col'] if 'Col' in o.data.color_attributes else None
    m = bpy.data.materials.get('raw ' + mat) or bpy.data.materials.new('raw ' + mat); o.data.materials.clear(); o.data.materials.append(m)
arm = bpy.data.objects['MISO rig']; obs = [bpy.data.objects[n] for n in ('skin', 'ladle', 'eyes', 'glint', 'face', 'bean', 'food', 'sip')]
for b in arm.pose.bones: b.matrix_basis.identity()
for o in obs:
    strip(o, o.name)
    for m in o.modifiers:
        if m.type == 'SUBSURF': m.levels = m.render_levels = LEVEL.get(o.name, 0); m.show_viewport = m.levels > 0
write('miso_raw', [arm] + obs)
for ed in json.load(open(os.path.join(model.ROOT, 'data', 'editions.json'), encoding='utf8')):
    o = bpy.data.objects.get('bowl'); o and bpy.data.objects.remove(o); o = model.bowl(ed)
    for m in list(o.modifiers): o.modifiers.remove(m)
    o.vertex_groups.clear(); o.data.materials.clear(); m = bpy.data.materials.get('raw bowl') or bpy.data.materials.new('raw bowl'); o.data.materials.append(m)
    for a in [a.name for a in o.data.color_attributes]: o.data.color_attributes.remove(o.data.color_attributes[a])
    write('bowl_' + ed['id'], [o])
