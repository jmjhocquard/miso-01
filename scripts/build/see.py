"""Pictures of poses and faces. blender -b MASTER --python scripts/build/see.py -- OUTDIR what ..."""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(os.path.dirname(HERE), 'anim')]
import bpy, numpy as np
import model, look, puppet as P
args = sys.argv[sys.argv.index('--') + 1:]; OUT = args[0]; os.makedirs(OUT, exist_ok=True); s = bpy.context.scene; arm = bpy.data.objects['MISO rig']; cam = look.stage(s, '#E7DCC4'); look.engine(s, 'eevee', 24)
def still(name, clip, frame=0, views=(('', {}),), **k):
    out, rep = P.solve(clip); model.pose(arm, model.at(out, frame)); bpy.context.view_layer.update()
    for v, q in views: look.aim(cam, **{**k, **q}); look.shot(os.path.join(OUT, name + v + '.png'))
what = args[1:]
if 'suite' in what: bpy.data.objects['bowl'].hide_render = bpy.data.objects['broth'].hide_render = bpy.data.objects['food'].hide_render = True
if 'home' in what:
    c = P.Clip('home', 2, 'bath'); still('bath', c, at=(.03, 0, .47), size=1.25, res=(800, 800), views=(('_0', dict(turn=0)), ('_1', dict(turn=28)), ('_2', dict(turn=100)), ('_3', dict(turn=180)), ('_4', dict(turn=15, lift=42)), ('_5', dict(turn=10, lift=6, at=(0, -.2, .46), size=.46))))
    c = P.Clip('home', 2, 'table'); still('table', c, at=(-.50, -.25, .40), size=1.2, res=(800, 800), views=(('_0', dict(turn=0)), ('_1', dict(turn=30)), ('_2', dict(turn=90)), ('_3', dict(turn=-140))))
if 'faces' in what:
    for f in P.FACES: c = P.Clip('f', 2, 'bath'); c.face(-1, f, 0); still('f_' + f, c, 1, at=(0, -.2, .475), size=.46, turn=8, lift=5, res=(400, 400))
if 'arms' in what:
    for a in P.ARMS: c = P.Clip('a', 2, 'table'); c.arm('LR', -1, a, 0); still('a_' + a, c, 1, at=(-.62, -.25, .32), size=.98, turn=24, lift=8, res=(440, 440))

if 'bowls' in what:
    import json
    c = P.Clip('home', 2, 'bath'); out, rep = P.solve(c); model.pose(arm, model.at(out, 0))
    for e in json.load(open(os.path.join(model.ROOT, 'data', 'editions.json'), encoding='utf8')):
        if len(what) > 1 and e['id'] not in what: continue
        old = bpy.data.objects['bowl']; bpy.data.objects.remove(old); o = model.bowl(e); model.rest(o); o.name = 'bowl'; o.data.materials.append(look.bowl(e)); o.parent = arm; m = o.modifiers.new('skeleton', 'ARMATURE'); m.object = arm
        for v, q in (('', dict(turn=12, lift=8)), ('_b', dict(turn=160, lift=-1))): look.aim(cam, at=(0, 0, .22), size=1.0, res=(720, 540), **q); look.shot(os.path.join(OUT, 'b_' + e['id'] + v + '.png'))
if 'suite' in what:
    """Pose validation: every pose from the front, the side, behind and three quarters, near the arms; one arm at a time shows whether both sides behave alike."""
    names = [w for w in what if w != 'suite'] or [n for n in P.ARMS if not n.startswith('rim')]
    for a in names:
        c = P.Clip('a', 2, 'table'); c.arm('LR', -1, a, 0)
        still('s_' + a, c, 1, res=(420, 420), views=(('_0', dict(turn=0, at=(-.66, -.25, .33), size=.92)), ('_1', dict(turn=45, at=(-.58, -.25, .33), size=.80)), ('_2', dict(turn=90, at=(-.66, -.25, .33), size=.80)), ('_3', dict(turn=150, at=(-.60, -.25, .33), size=.80))))
if 'near' in what:
    for f in [w for w in what if w != 'near'] or ['calm', 'laugh', 'yawn', 'asleep']:
        c = P.Clip('f', 2, 'bath'); c.face(-1, f, 0); still('n_' + f, c, 1, res=(640, 640), views=(('_0', dict(turn=4, lift=3, at=(0, -.2, .465), size=.27)), ('_1', dict(turn=48, lift=3, at=(.03, -.18, .465), size=.27))))
