"""The large pictures of the site and of the downloads, in Cycles. Pictures that exist are kept.
blender -b --factory-startup --python scripts/build/plates.py -- OUTDIR SAMPLES [name ...]"""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'anim')]
import bpy, model, look, puppet as P, clips
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]; OUT, SAMPLES, only = a[0], int(a[1]), a[2:]; os.makedirs(OUT, exist_ok=True)
EDS = {e['id']: e for e in json.load(open(os.path.join(model.ROOT, 'data', 'editions.json'), encoding='utf8'))}; SERVED = dict(ripple='shinshu', barrel='aka', pod='shiro', koji='hatcho', tofu='shiro', kabocha='aka', dashi='shinshu', mended='hatcho'); solved = {}
def scene(bowl='ripple', broth=None, ground='#E9B044', clip='Soak', frame=0, turn=16, warm=1., wall=300, at=None):
    """A clean table with him, his bowl and a backdrop that bends up behind them without a line."""
    O = model.build(bowl, broth or SERVED[bowl], 2); s = bpy.context.scene; cam = look.stage(s, ground, warm); look.engine(s, 'cycles', SAMPLES); s.cycles.device = 'CPU' if os.environ.get('CPU') else s.cycles.device; s.render.threads_mode = 'FIXED'; s.render.threads = 12; arm = O['rig']
    if clip not in solved: solved[clip] = P.solve(clips.CLIPS[clip]())[0]
    model.pose(arm, model.at(solved[clip], frame)); bpy.data.objects['sweep'].hide_render = True
    if at:                                                                                       # he stands beside the bowl: the lamps come to him and go round with the camera
        from mathutils import Matrix
        bpy.context.view_layer.update(); M = Matrix.Translation(at) @ Matrix.Rotation(math.radians(turn), 4, 'Z')
        for o in bpy.data.objects:
            if o.type == 'LIGHT': o.matrix_world = M @ o.matrix_world
    n, V, F = 40, [], []; prof = [(-14, 0)] + [(3.4 + 3. * math.sin(t * math.pi / 2 / n), 3. - 3. * math.cos(t * math.pi / 2 / n)) for t in range(n + 1)] + [(6.4, 16)]
    for y, z in prof: V += [(-24, y, z), (24, y, z)]
    F = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(prof) - 1)]; me = bpy.data.meshes.new('cove'); me.from_pydata(V, [], F); o = bpy.data.objects.new('cove', me); s.collection.objects.link(o); [setattr(p, 'use_smooth', True) for p in me.polygons]; me.materials.append(look.paper(ground)); o.rotation_euler[2] = math.radians(turn)
    bg = next(n for n in s.world.node_tree.nodes if n.type == 'BACKGROUND'); g = look.lin(ground); bg.inputs[0].default_value = tuple(.45 * c + .55 for c in g[:3]) + (1,); bg.inputs[1].default_value = .62
    def lamp(name, loc, size, power, aim): l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = (1, .95, .88); q = bpy.data.objects.new(name, l); s.collection.objects.link(q); q.location = loc; q.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); q.visible_glossy = False
    b = math.radians(turn); lamp('wall', (2.2 * -math.sin(b), 2.2 * math.cos(b), 5.5), (9, 3), wall, (4.5 * -math.sin(b), 4.5 * math.cos(b), .6))   # light for the backdrop only: he keeps his shape
    return O, cam
def hide(O, *names): [setattr(O[n], 'hide_render', True) for n in names]
HIM = ('skin', 'ladle', 'eyes', 'glint', 'face', 'bean', 'sip')
def extra(O, ed, at, turn=0, full=False):
    """Another bowl beside his, empty or with soup in it."""
    o = model.bowl(EDS[ed]); [o.modifiers.remove(m) for m in list(o.modifiers)]; o.name = 'bowl ' + ed; m = look.bowl(EDS[ed]); m.name = 'glaze ' + ed; o.data.materials.append(m); o.location = at; o.rotation_euler[2] = math.radians(turn)
    if full:
        b = O['broth'].copy(); b.data = O['broth'].data; [b.modifiers.remove(m) for m in list(b.modifiers)]; b.parent = None; b.location = at; bpy.context.scene.collection.objects.link(b)
def keep(O): O['bowl'].data.materials[0].name = 'glaze kept'
def shelf():
    O, cam = scene('ripple', ground='#EFC46A', clip='HeroPose', frame=62, turn=0); keep(O); O['rig'].location = (.78, -.42, 0); O['bowl'].hide_render = O['broth'].hide_render = O['food'].hide_render = True
    for i, (ed, t) in enumerate((('barrel', 20), ('pod', -20), ('koji', 10), ('ripple', 0), ('tofu', 30), ('dashi', -30), ('kabocha', 12), ('mended', 14))): extra(O, ed, (-3.02 + i * .863, .42 + .10 * (i % 2), 0), t)
    bpy.data.objects['strip'].hide_render = True
    for n in ('key', 'fill'): bpy.data.objects[n].data.size *= 2.6; bpy.data.objects[n].data.energy *= 3.4; bpy.data.objects[n].location *= 1.7
    look.aim(cam, at=(0, 0, .39), turn=0, lift=11, size=2.52, res=(3200, 1200))
def bath(): O, cam = scene('ripple', ground='#1D3767', turn=24); hide(O, *HIM); look.aim(cam, at=(.0, 0, .17), turn=24, lift=27, size=.92, res=(2200, 1700))
def cup(ed, turn): O, cam = scene(ed, ground=EDS[ed]['ground'] if ed not in ('tofu', 'dashi') else '#C9D3DD', turn=turn); hide(O, *HIM); look.aim(cam, at=(0, 0, .175), turn=turn, lift=17, size=.93, res=(900, 760))
def mark(): O, cam = scene(ground='#E9B044', clip='Stand', frame=40); at = P.TABLE; look.aim(cam, at=(at[0] - .06, at[1] - .16, .47), turn=-14, lift=6, size=.36, res=(1500, 1800))
def bean(): O, cam = scene(ground='#B9CFAF'); look.aim(cam, at=(.255, -.05, .655), turn=34, lift=20, size=.34, res=(1600, 1200))
def seam(): O, cam = scene('mended', ground='#D9C9A6', turn=14); hide(O, *HIM); look.aim(cam, at=(.10, -.24, .22), turn=22, lift=10, size=.33, res=(1600, 1200))
def rope(): O, cam = scene('barrel', ground='#C4764A', turn=18); hide(O, *HIM); look.aim(cam, at=(.02, -.30, .20), turn=4, lift=8, size=.34, res=(1200, 1500))
def soup(): O, cam = scene('ripple', ground='#1D3767', turn=10); hide(O, *HIM); look.aim(cam, at=(-.02, -.10, .28), turn=10, lift=64, size=.52, res=(1800, 1200))
def feet():
    """He stands on tiptoe and looks over the rim of his own bowl, seen from behind."""
    solved['PeekIn'] = P.solve(clips.CLIPS['PeekIn']())[0]; p = [float(v) for v in solved['PeekIn']['miso'][0][100]]; O, cam = scene(ground='#BFD3E6', clip='PeekIn', frame=100, turn=-128, at=(p[0], p[1], 0)); look.aim(cam, at=(p[0] * .74, p[1] * .74, .195), turn=-128, lift=5, size=.66, res=(2000, 1000))
def wide(): O, cam = scene('ripple', ground='#E9B044', clip='Greet', frame=44); look.aim(cam, at=(-.52, 0, .47), turn=14, lift=9, size=1.28, res=(3840, 2160))
def tall(): O, cam = scene('koji', ground='#1D3767', clip='Happy', frame=74); look.aim(cam, at=(.03, 0, .68), turn=12, lift=9, size=1.16, res=(1440, 3120))
def share(): O, cam = scene('ripple', ground='#E9B044', clip='Greet', frame=44); look.aim(cam, at=(-.47, 0, .46), turn=14, lift=9, size=1.14, res=(1200, 630))
def sheet(turn):
    O, cam = scene(ground='#EBD9B4', clip='Stand', frame=0, turn=turn, warm=.8, wall=230, at=(*P.TABLE[:2], 0)); O['bowl'].hide_render = O['broth'].hide_render = O['food'].hide_render = True; look.aim(cam, at=(*P.TABLE[:2], .45), turn=turn, lift=5, size=1.12, res=(1300, 1300))
JOBS = dict(shelf=shelf, bath=bath, mark=mark, bean=bean, seam=seam, rope=rope, soup=soup, feet=feet, wide=wide, tall=tall, share=share, **{f'cup_{e}': (lambda e=e, t=t: cup(e, t)) for e, t in dict(ripple=12, barrel=20, pod=0, koji=14, tofu=22, kabocha=10, dashi=0, mended=14).items()}, **{f'sheet_{n}': (lambda t=t: sheet(t)) for n, t in dict(front=0, three=34, side=90, back=180).items()})
for n, job in JOBS.items():
    f = os.path.join(OUT, n + '.png')
    if (only and n not in only) or (not only and os.path.exists(f)): continue
    job(); look.shot(f); print('PLATE', n, flush=True)
