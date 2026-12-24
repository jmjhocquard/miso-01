"""MISO / 01 - carton for the website: base and lid as two nodes in metres, standing on the floor, plus their print maps.
run: ./run.sh py scripts/miso_export_carton.py      Never saves over blender/miso_01.blend."""
import bpy, os
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'exports', 'source')
os.makedirs(os.path.join(OUT, 'prints'), exist_ok=True)
s = bpy.context.scene
bpy.data.collections['MISO_Packaging'].hide_viewport = False
box = bpy.data.objects['PACK_Carton']
box.parent = None
box.location, box.rotation_euler, box.scale = (0, 0, 0), (0, 0, 0), (.1, .1, .1)      # 1 BU = 10 cm in the source
mat = {}
bpy.ops.object.select_all(action='DESELECT')
for n in ('PACK_Base', 'PACK_Lid'):
    o = bpy.data.objects[n]
    o.hide_set(False)
    o.select_set(True)
    o.data = o.data.copy()
    for i, m in enumerate(('carton_' + n[5:].lower(), 'carton_core')):
        if m not in mat:
            mat[m] = bpy.data.materials.new(m)
            next(x for x in mat[m].node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Base Color'].default_value = (*{'carton_base': (.079, .087, .026), 'carton_lid': (.86, .75, .55), 'carton_core': (.80, .58, .26)}[m], 1)
        o.data.materials[i] = mat[m]
box.hide_set(False)
box.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'miso_01_carton_raw.glb'), export_format='GLB', use_selection=True, export_yup=True, export_animations=False, export_apply=True,
                          export_attributes=False, export_vertex_color='NONE', export_materials='EXPORT', export_extras=False, export_copyright='MISO / 01 character design. All rights reserved.')
for n in ('SleeveA', 'SleeveB', 'Lid'):                       # distances to the edge of each colour, halved: they stay smooth
    im = bpy.data.images['PRINT_' + n]
    w, h = im.size
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    px = px.reshape(h, w, 4)[: h // 2 * 2, : w // 2 * 2]
    px = (px[0::2, 0::2] + px[1::2, 0::2] + px[0::2, 1::2] + px[1::2, 1::2]) / 4
    out = bpy.data.images.new('half_' + n, px.shape[1], px.shape[0], alpha=False)
    out.colorspace_settings.name = 'Non-Color'
    px[..., 3] = 1
    out.pixels.foreach_set(px.ravel())
    out.filepath_raw, out.file_format = os.path.join(OUT, 'prints', n + '.png'), 'PNG'
    out.save()
    print('PRINT', n, (w, h), '->', px.shape[1::-1], round(os.path.getsize(out.filepath_raw) / 1000), 'KB')
print('CARTON', round(os.path.getsize(os.path.join(OUT, 'miso_01_carton_raw.glb')) / 1000), 'KB')
