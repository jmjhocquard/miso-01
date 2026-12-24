"""Final Cycles renders. ./run.sh py scripts/miso_final.py stills [all|NAME,NAME..] | try NAMES OUTDIR [SCALE] | loop [START END]
Stills go to renders/, loop frames to renders/loop_frames/. One GPU job at a time."""
import bpy, os, sys, time, math
from mathutils import Matrix, Vector
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
a = sys.argv[sys.argv.index('--') + 1:]
s = bpy.context.scene
p = bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type = 'HIP'
p.get_devices()
for d in p.devices:
    d.use = d.type == 'HIP'
assert any(d.use for d in p.devices), 'no HIP device: render with CPU instead'
s.render.engine = 'CYCLES'
s.cycles.device = 'GPU'
s.cycles.use_denoising = True
s.cycles.denoising_use_gpu = True
s.render.use_persistent_data = True
s.render.image_settings.file_format = 'PNG'
s.render.image_settings.color_mode = 'RGB'
s.render.use_stamp_filename = False                       # Blender would write the full path of the scene into every picture


def use_action(name):
    act = bpy.data.actions[name]
    for idb in (bpy.data.objects['MISO_Rig'], bpy.data.objects['MISO_Mouth'].data.shape_keys):
        idb.animation_data.action = act
        idb.animation_data.action_slot = next(x for x in act.slots if x.target_id_type == idb.id_type)
    s.frame_set(1)


def stage(az, box, action):
    bpy.data.objects['STUDIO_Pivot'].rotation_euler[2] = math.radians(az)
    bpy.data.collections['MISO_Packaging'].hide_render = not box
    use_action(action)


def size(w, h):
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100


def toy():
    return [o for o in bpy.data.objects if o.type == 'MESH' and o.name.startswith('MISO_')]


def clay(on):
    """Plain clay on the toy only: paint and gloss go, light and background stay."""
    if on:
        m = bpy.data.materials.get('REVIEW_Clay') or bpy.data.materials.new('REVIEW_Clay')
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value, b.inputs['Roughness'].default_value = (.40, .375, .345, 1), .55
    for o in toy():
        for sl in o.material_slots:
            if on:
                KEPT[o.name, sl.slot_index] = (sl.link, sl.material)
                sl.link, sl.material = 'OBJECT', m
            else:
                sl.link, sl.material = KEPT[o.name, sl.slot_index]


def controls():
    """The control shapes of the rig as thin glowing wires: orange for the ones that move by hand, olive for the rest pose of the stalk."""
    rig, out = bpy.data.objects['MISO_Rig'], []
    dg = bpy.context.evaluated_depsgraph_get()
    pose = rig.evaluated_get(dg).pose
    for name, colour in (('hand', (.76, .13, .014, 1)), ('stalk', (.055, .075, .012, 1))):
        m = bpy.data.materials.new('RIG_' + name)
        nt = m.node_tree
        e = nt.nodes.new('ShaderNodeEmission')
        e.inputs[0].default_value = colour
        nt.links.new(e.outputs[0], next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL').inputs['Surface'])
    for pb in pose.bones:
        src = rig.pose.bones[pb.name]
        if not pb.name.startswith('CTRL_') or not src.custom_shape:
            continue
        me = src.custom_shape.data
        mat = rig.matrix_world @ pb.matrix @ Matrix.LocRotScale(src.custom_shape_translation, src.custom_shape_rotation_euler, src.custom_shape_scale_xyz * (src.bone.length if src.use_custom_shape_bone_size else 1))
        cu = bpy.data.curves.new('rig', 'CURVE')
        cu.dimensions, cu.bevel_depth, cu.bevel_resolution = '3D', .0065, 3
        for ed in me.edges:
            sp = cu.splines.new('POLY')
            sp.points.add(1)
            for pt, v in zip(sp.points, ed.vertices):
                pt.co = (*(mat @ me.vertices[v].co), 1)
        cu.materials.append(bpy.data.materials['RIG_stalk' if 'crest' in pb.name or 'bowl' in pb.name else 'RIG_hand'])
        o = bpy.data.objects.new('rig', cu)
        s.collection.objects.link(o)
        out.append(o)
    print('CONTROLS drawn:', len(out))
    return out


def glance(action, deg):
    """Turns the eyes of a pose sideways for one picture (degrees, + is away from the ladle). The scene is never saved from here."""
    for bag in bpy.data.actions[action].layers[0].strips[0].channelbags:
        for fc in bag.fcurves:
            if fc.data_path == 'pose.bones["CTRL_look"].location' and fc.array_index == 0:
                old = fc.keyframe_points[0].co.y
                for k in fc.keyframe_points:
                    k.co.y = k.handle_left.y = k.handle_right.y = .55 * math.tan(math.radians(deg))
                fc.update()
                return old
    raise RuntimeError('no gaze curve in ' + action)


def contact(d):
    """Reach of the contact darkening in the paper: a carton needs more of it than two shoes."""
    n = next(n for n in bpy.data.objects['STUDIO_Cyclorama'].data.materials[0].node_tree.nodes if n.type == 'AMBIENT_OCCLUSION')
    v = n.inputs['Distance']
    old, v.default_value = v.default_value, d
    return old


def raking_light():
    """A narrow light almost in the plane of the soles, everything else turned down: pressed marks need shadows."""
    keep = [(o, o.data.energy) for o in bpy.data.objects if o.type == 'LIGHT']
    for o, e in keep:
        o.data.energy = e * .55
    l = bpy.data.lights.new('rake', 'AREA')
    l.shape, l.size, l.size_y, l.energy = 'RECTANGLE', .5, 1.6, 60
    o = bpy.data.objects.new('rake', l)
    s.collection.objects.link(o)
    o.location = Vector((-2.6, -1.05, 2.5))
    o.rotation_euler = (Vector((0, -.12, 1.1)) - o.location).to_track_quat('-Z', 'Y').to_euler()
    return keep, o


KEPT = {}
# cameras stored in the scene: (camera, width, height, samples)
STILLS = {'hero': ('CAM_Hero', 2560, 3200, 256), 'packshot': ('CAM_Pack', 3072, 1920, 192), 'detail_ladle': ('CAM_Detail_Ladle', 1920, 1920, 256),
          'detail_face': ('CAM_Detail_Face', 1920, 1920, 192),
          'turn_front': ('CAM_Turn_Front', 1280, 1600, 160), 'turn_three_quarter': ('CAM_Turn_ThreeQuarter', 1280, 1600, 160),
          'turn_side': ('CAM_Turn_Side', 1280, 1600, 160), 'turn_back': ('CAM_Turn_Back', 1280, 1600, 160),
          'paint': ('CAM_Hero', 1280, 1600, 160), 'clay': ('CAM_Hero', 1280, 1600, 160)}
# details: camera azimuth, target (toy heights), distance, lens, turn of the light against the camera, height of the camera in degrees, f-stop, width, height, samples, tilt of the toy
DETAILS = {'detail_hand_open': (-4, (.362, -.05, .222), 3.3, 145, 0, 7, 5.6, 1920, 1920, 192, 0),
           'detail_hand_belly': (-34, (-.275, -.17, .262), 3.3, 135, 0, 8, 5.6, 1920, 1920, 192, 0),
           'detail_feet': (-19, (.012, -.10, .098), 4.1, 112, 0, 6, 5.0, 2400, 1500, 192, 0),
           'detail_soles': (0, (.0, .10, .690), 4.9, 100, 0, 2, 6.3, 2400, 1500, 192, -84),
           'detail_back': (158, (.07, .10, .60), 5.6, 85, 0, 6, 3.2, 1920, 1920, 192, 0)}
ALL = [*STILLS, *DETAILS, 'rig']


def still(n, scale=1.0, fast=False):
    old, tilt = s.camera, 0
    if n in STILLS:
        cam, w, h, spp = STILLS[n]
        c = s.camera = bpy.data.objects[cam]
        if n == 'packshot':                                  # it eyes the box
            HERO_GAZE = math.degrees(math.atan(glance('POSE_Hero', 34) / .55))
            near = contact(.17)
        stage(c['studio_az'], c['show_box'], c['action'])
    elif n in DETAILS:
        az, tgt, dist, lens, turn, el, f, w, h, spp, tilt = DETAILS[n]
        stage(az + turn, 0, 'POSE_Hero')
        c = bpy.data.objects.new('shot', bpy.data.cameras.new('shot'))
        s.collection.objects.link(c)
        a_, e_, t = math.radians(az), math.radians(el), Vector(tgt) * 1.8
        d = Vector((math.sin(a_) * math.cos(e_), -math.cos(a_) * math.cos(e_), math.sin(e_)))
        c.location, c.rotation_euler = t + d * dist, (-d).to_track_quat('-Z', 'Y').to_euler()
        c.data.lens, c.data.sensor_width, c.data.dof.use_dof, c.data.dof.aperture_fstop, c.data.dof.focus_distance = lens, 36, True, f, dist - .12
        s.camera = c
    else:                                                    # the rig: clay figure without a background, control shapes in front of it
        w, h, spp = 1600, 1000, 96
        stage(-19, 0, 'POSE_Neutral')
    s.cycles.samples = 24 if fast else spp
    size(round(w * scale), round(h * scale))
    out = os.path.join(ROOT, 'renders', f'miso_01_{n}.png') if not fast else os.path.join(os.path.abspath(a[2]), f'{n}.png')
    s.render.filepath = out
    if n == 'clay':
        clay(True)
    if tilt:                                                 # turned over in the hand: the soles face the camera
        rig = bpy.data.objects['MISO_Rig']
        rig.rotation_euler, rig.location = (math.radians(tilt), 0, 0), (0, 0, .62 * 1.8)
        lamps = raking_light()
    if n == 'rig':
        clay(True)
        floor = bpy.data.objects['STUDIO_Cyclorama']
        floor.visible_camera = False
        s.render.film_transparent, s.render.image_settings.color_mode = True, 'RGBA'
        for i, az in enumerate((-19, 71)):
            stage(az, 0, 'POSE_Neutral')
            c = bpy.data.objects['CAM_Turn_Front']
            s.camera = c
            size(round(w * scale / 2), round(h * scale))
            s.render.filepath = out[:-4] + f'_{i}a.png'
            bpy.ops.render.render(write_still=True)
            hidden = [o for o in toy() if not o.hide_render]
            wires = controls()
            for o in hidden:
                o.hide_render = True
            s.render.filepath = out[:-4] + f'_{i}b.png'
            bpy.ops.render.render(write_still=True)
            for o in hidden:
                o.hide_render = False
            for o in wires:
                bpy.data.objects.remove(o)
        s.render.film_transparent, s.render.image_settings.color_mode, floor.visible_camera = False, 'RGB', True
        clay(False)
        return
    bpy.ops.render.render(write_still=True)
    if n == 'clay':
        clay(False)
    if n == 'packshot':
        glance('POSE_Hero', HERO_GAZE)
        contact(near)
    if tilt:
        rig.rotation_euler, rig.location = (0, 0, 0), (0, 0, 0)
        bpy.data.objects.remove(lamps[1])
        for o, e in lamps[0]:
            o.data.energy = e
    s.camera = old


t0 = time.time()
if a[0] in ('stills', 'try'):                                # try NAMES OUTDIR [SCALE]: small and quick, for framing
    fast = a[0] == 'try'
    for n in (a[1].split(',') if len(a) > 1 and a[1] != 'all' else ALL):
        still(n, float(a[3]) if fast and len(a) > 3 else .25 if fast else 1.0, fast)
        print('STILL', n, round(time.time() - t0, 1), 's', flush=True)
else:
    f0, f1 = (int(a[1]), int(a[2])) if len(a) > 2 else (1, 144)
    c = s.camera = bpy.data.objects['CAM_Loop']
    stage(c['studio_az'], 0, c['action'])
    size(1080, 1350)
    s.cycles.samples = 48
    os.makedirs(os.path.join(ROOT, 'renders', 'loop_frames'), exist_ok=True)
    for f in range(f0, f1 + 1):
        s.frame_set(f)
        s.render.filepath = os.path.join(ROOT, 'renders', 'loop_frames', f'f_{f:04d}.png')
        bpy.ops.render.render(write_still=True)
    print('LOOP', f0, f1, round(time.time() - t0, 1), 's', flush=True)
