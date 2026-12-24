"""Review evidence: unposed orthographic views and macros, in final materials and in plain clay.
./run.sh py scripts/miso_evidence.py OUTDIR [ortho|macro|all|NAME,NAME..] [final,clay] [SIZE] [cycles|eevee] [ACTION]
Clay removes paint and gloss, so only the form is judged. Coordinates are toy heights, camera-left = .R."""
import bpy, os, sys, math, time
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:] + [None] * 6
OUT, WHAT, LOOKS, SIZE = os.path.abspath(a[0]), a[1] or 'all', (a[2] or 'final,clay').split(','), int(a[3] or 1000)
os.makedirs(OUT, exist_ok=True)
S = 1.8
s = bpy.context.scene
act = bpy.data.actions[a[5] or 'POSE_Neutral']
for idb in (bpy.data.objects['MISO_Rig'], bpy.data.objects['MISO_Mouth'].data.shape_keys):
    idb.animation_data.action = act
    idb.animation_data.action_slot = next(x for x in act.slots if x.target_id_type == idb.id_type)
s.frame_set(1)
p = bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type = 'HIP'
p.get_devices()
for d in p.devices:
    d.use = d.type == 'HIP'
s.render.engine = 'CYCLES'
s.cycles.device = 'GPU'
s.cycles.samples = 48
s.cycles.use_denoising = True
s.cycles.denoising_use_gpu = True
s.render.use_persistent_data = True
if a[4] == 'eevee':                      # quick look while the GPU is busy elsewhere
    s.render.engine = 'BLENDER_EEVEE'
    s.eevee.taa_render_samples = 64
s.render.resolution_percentage = 100
bpy.data.collections['MISO_Packaging'].hide_render = True
clay = bpy.data.materials.new('REVIEW_Clay')
b = next(n for n in clay.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
b.inputs['Base Color'].default_value = (.42, .40, .37, 1)
b.inputs['Roughness'].default_value = .55
floor = bpy.data.objects['STUDIO_Cyclorama']
# name: (direction from target to camera, target, frame height), all in toy heights
ORTHO = {'front': ((0, -1, 0), (.03, 0, .51), 1.14), 'back': ((0, 1, 0), (.03, 0, .51), 1.14), 'left': ((1, 0, 0), (0, -.02, .51), 1.14),
         'right': ((-1, 0, 0), (0, -.02, .51), 1.14), 'top': ((0, -.0001, 1), (.03, -.02, .5), 1.14), 'under': ((0, -.0001, -1), (.03, -.02, .5), 1.14),
         'tq_front': ((-.62, -.78, .12), (.03, 0, .51), 1.18), 'tq_back': ((.62, .78, .12), (.03, 0, .51), 1.18)}
HL, HR = (.362, -.045, .205), (-.362, -.045, .205)
FL, FR = (.150, -.05, .05), (-.150, -.05, .05)
MACRO = {'handL_front': ((.15, -1, .05), HL, .27), 'handL_outer': ((1, -.15, .1), HL, .27), 'handL_back': ((.1, 1, .05), HL, .27), 'handL_below': ((.1, -.45, -1), HL, .27),
         'handR_front': ((-.15, -1, .05), HR, .27), 'handR_outer': ((-1, -.15, .1), HR, .27), 'handR_back': ((-.1, 1, .05), HR, .27),
         'feet_front': ((0, -1, .12), (0, -.05, .06), .36), 'footL_outer': ((1, -.1, .1), FL, .36), 'footL_top': ((.1, -.5, 1), FL, .36),
         'footR_inner': ((1, -.35, .15), FR, .36), 'feet_heels': ((0, 1, .12), (0, 0, .06), .36), 'feet_soles': ((0, -.0001, -1), (0, -.06, 0), .62),
         'shoulderL': ((.6, -.8, .25), (.21, 0, .34), .26), 'shoulderR_front': ((-.6, -.8, .25), (-.21, 0, .33), .30), 'shoulderR_back': ((-.6, .8, .25), (-.21, 0, .34), .26),
         'shoulderR_below': ((-.45, -.6, -.55), (-.215, 0, .325), .28), 'shoulderL_below': ((.45, -.6, -.55), (.215, 0, .325), .28),
         'face': ((0, -1, .02), (0, -.2, .59), .40), 'eyeR': ((-.35, -1, .05), (-.128, -.2, .603), .19), 'mouth': ((.05, -1, 0), (.03, -.25, .51), .16), 'eyeL_profile': ((1, -.12, 0), (.128, -.22, .60), .22), 'eyeR_below': ((-.5, -1, -.5), (-.128, -.2, .60), .22),
         'ladle': ((.45, -.8, .45), (.334, -.14, .845), .30), 'bean': ((.25, -.6, .9), (.334, -.14, .83), .20), 'crest_root': ((-.2, -1, .3), (-.02, 0, .86), .34),
         'print_rear': ((0, 1, .25), (.03, .15, .72), .34), 'print_cheek': ((-1, -.55, 0), (-.27, -.1, .57), .26), 'podL': ((.8, -.6, .1), (.39, 0, .53), .40),
         'hoop': ((0, -1, .1), (0, -.22, .21), .22)}


BONE = {'handL': 'mitt.L', 'handR': 'mitt.R', 'footL': 'foot.L', 'footR': 'foot.R', 'shoulderL': 'chest', 'shoulderR': 'chest', 'face': 'head', 'eyeR': 'head', 'eyeL': 'head',
        'mouth': 'head', 'crest': 'head', 'print': 'head', 'ladle': 'bowl', 'bean': 'bowl', 'podL': 'pod_2.L', 'hoop': 'body'}


def shoot(name, spec, look, size):
    dv, tgt, h = Vector(spec[0]).normalized(), Vector(spec[1]) * S, spec[2] * S
    bone = BONE.get(name.split('_')[0])
    if bone:                                 # close-ups follow the posed part
        p_ = bpy.data.objects['MISO_Rig'].pose.bones['DEF_' + bone]
        tgt = p_.matrix @ p_.bone.matrix_local.inverted() @ tgt
    cd = bpy.data.cameras.new('rev')
    c = bpy.data.objects.new('rev', cd)
    s.collection.objects.link(c)
    cd.type = 'ORTHO'
    cd.ortho_scale = h
    cd.clip_end = 60
    c.location = tgt + dv * 9
    c.rotation_euler = (-dv).to_track_quat('-Z', 'Y').to_euler()
    flat = abs(dv.z) > .95
    if not flat:
        bpy.data.objects['STUDIO_Pivot'].rotation_euler[2] = math.atan2(dv.x, -dv.y)
    else:
        c.rotation_euler = (0, 0, 0) if dv.z > 0 else (math.pi, 0, 0)
        bpy.data.objects['STUDIO_Pivot'].rotation_euler[2] = 0
    below = dv.z < -.05
    floor.hide_render = below
    bg = next(n for n in s.world.node_tree.nodes if n.type == 'BACKGROUND')
    keep = bg.inputs[1].default_value
    if below:
        bg.inputs[1].default_value = .9
    s.camera = c
    s.view_layers[0].material_override = clay if look == 'clay' else None
    s.render.resolution_x = s.render.resolution_y = size
    s.render.filepath = os.path.join(OUT, f'{name}_{look}.png')
    bpy.ops.render.render(write_still=True)
    bg.inputs[1].default_value = keep
    bpy.data.objects.remove(c)


t0, n = time.time(), 0
for look in LOOKS:
    for group, table, size in (('ortho', ORTHO, SIZE), ('macro', MACRO, int(SIZE * .8))):
        if WHAT in (group, 'all') or set(WHAT.split(',')) & set(table):
            for k, v in table.items():
                if WHAT not in (group, 'all') and k not in WHAT.split(','):
                    continue
                shoot(k, v, look, size)
                n += 1
print('EVIDENCE', n, 'images', round(time.time() - t0, 1), 's')
