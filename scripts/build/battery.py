"""Pose battery: the poses in which shoulders, hands, skin and bowl are looked at. Six of them are bad weather: he never strikes them on purpose.
blender -b scripts/blend/miso_v3.blend --python scripts/build/battery.py -- OUT [name,name|all|weather] [width] [height] [samples] [ground]      clay, one picture per pose; `making.cjs` joins them"""
import sys, os, time, math
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
S = lambda t, **k: [t.set(a, **b) for a, b in k.items()]
def waterline(t):
    """The clips bake the edge of the broth from the solver. A pose has to ask for it."""
    import slosh, props
    b = t.P['CTRL_body']; q = b.scale[2]; travel = b.location[2] + .10 * (q - 1); h = slosh.interp(travel, slosh.LEVEL_Z, slosh.LEVEL_H); x, y, k = props.shore(h, b.location[2], q, *b.rotation_euler[:2], b.location[0], b.location[1], b.rotation_euler[2])
    t.set('broth', loc=(0, 0, h)); t.set('shore', loc=(x, y, h), rot=(0, 0, math.degrees(b.rotation_euler[2]))); t.P['CTRL_shore'].scale = (k, k, 1)
def arms_up(t):
    from pose import settled; settled(t); S(t, body=dict(loc=(0, 0, .035), squash=1.05), shoulder_L=dict(loc=(0, 0, .035)), shoulder_R=dict(loc=(0, 0, .035)), face=dict(blink_L=-.6, blink_R=-.4)); o = dict(curl_1=-.4, curl_2=-.4, thumb=-.4, spread=.6)
    t.hand('L', (.36, -.14, .56), (.35, -.1, 1), (0, 1, .1), **o); t.hand('R', (-.36, -.16, .54), (-.35, -.1, 1), (0, 1, .1), **o)
def arms_down(t):
    from pose import settled; settled(t); o = dict(curl_1=.1, curl_2=.1, thumb=0, spread=.1); S(t, body=dict(loc=(0, 0, .030)))
    t.hand('L', (.345, -.17, .27), (.10, -.05, -1), (1, -.4, .1), **o); t.hand('R', (-.335, -.19, .27), (-.10, -.05, -1), (-1, -.4, .1), **o)
def fists(t):
    from pose import hang, lie, settled; settled(t); k = dict(dz=.05, dr=.02, pi=-20, c1=.36, c2=.36, th=.6, sp=-.25); hang(t, 50, **k); lie(t, -42, **k); S(t, body=dict(loc=(0, 0, .015)), face=dict(blink_L=.5, blink_R=.5, squint_L=.4, squint_R=.4))
def wrung(t):
    from pose import settled; settled(t); S(t, body=dict(loc=(0, 0, .010), rot=(0, 0, 42)), bend=dict(rot=(0, -10, 0)), ladle=dict(rot=(0, 10, 0)))
def pressed(t):
    from pose import settled; settled(t); S(t, body=dict(loc=(0, 0, -.035), squash=.82), shoulder_L=dict(loc=(0, 0, .04)), shoulder_R=dict(loc=(0, 0, .04)), bend=dict(rot=(0, 34, 0)), face=dict(blink_L=.9, blink_R=.9, squint_L=.8, squint_R=.8))
def pulled(t):
    from pose import settled; settled(t); S(t, body=dict(loc=(0, 0, .075), rot=(-3, 0, 0), squash=1.14), shoulder_L=dict(loc=(0, 0, -.045)), shoulder_R=dict(loc=(0, 0, -.045)), bend=dict(rot=(0, -42, 0)), ladle=dict(rot=(0, 24, 0)), face=dict(blink_L=-1, blink_R=-1, squint_L=-.6, squint_R=-.6))
def tipped(t):
    from pose import settled; settled(t); S(t, bowl=dict(rock_y=16.), body=dict(loc=(0, 0, .010), rot=(0, -15, 0)), bend=dict(rot=(0, 24, 0)), face=dict(blink_L=-.5, blink_R=0))
def bowed(t):
    from pose import settled; settled(t); S(t, body=dict(loc=(0, .012, .008), rot=(17, 4, 0)), bend=dict(rot=(0, 30, 0)), ladle=dict(rot=(0, -20, 0)), face=dict(blink_L=.35, blink_R=.35), gaze=dict(loc=(0, 0, -.25)))
OWN = {f.__name__: f for f in (arms_up, arms_down, fists, wrung, pressed, pulled, tipped, bowed)}
WEATHER = ('arms_up', 'wrung', 'pressed', 'pulled', 'tipped', 'bowed')
# neutral, at ease, asleep, startled, one hand free, open hand, weight shift, on the edge of the ring, turned, leaning over, eyes on the soup, eyes on the ladle, a bean in play, signature, then the hard ones
ALL = ('rest', 'settled', 'leaning', 'asleep', 'startled', 'Greet@40', 'MakeRoom@30', 'Rock@20', 'TurnAway@40', 'Closer@72', 'Dip@66', 'LostBean@40', 'Serve@56', 'Hop@24') + tuple(OWN)
def strike(t, name):
    import bpy, pose, anim
    if '@' in name: c, f = name.split('@'); anim.assign(t.arm, bpy.data.actions[c]); bpy.context.scene.frame_set(int(f)); return
    t.arm.animation_data and setattr(t.arm.animation_data, 'action', None); t.neutral(); ({**pose.POSES, **OWN})[name](t); waterline(t); t.arm.update_tag(); bpy.context.view_layer.update()
def frame(cam, piv, d, at, h):
    from mathutils import Vector
    d = Vector(d).normalized(); c = cam.data; c.sensor_fit = 'VERTICAL'; c.sensor_height = 24; c.lens = 85; c.clip_start = .02; cam.location = Vector(at) + d * (h * 85 / 24); cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); piv.rotation_euler[2] = math.atan2(d.x, -d.y)
def main():
    import bpy, pose, lookdev, closeup
    a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; names = {'all': ALL, 'weather': WEATHER}.get(a[1] if len(a) > 1 else 'all') or a[1].split(','); w, h, n = (int(a[i]) if len(a) > i else v for i, v in ((2, 640), (3, 640), (4, 32))); s = bpy.context.scene; os.makedirs(out, exist_ok=True)
    t = pose.Toy(); piv, cam = lookdev.stage(s, a[5] if len(a) > 5 else '#E2D7BF'); closeup.dress('clay'); lookdev.stage_floor(a[5] if len(a) > 5 else '#E2D7BF'); lookdev.engine(s, 'cycles', n); r = s.render; r.resolution_x, r.resolution_y = w, h; r.image_settings.file_format = 'PNG'
    for q in names:
        t0 = time.time(); strike(t, q); frame(cam, piv, (-.42, -.90, .26), (.045, 0, .50), 1.24); r.filepath = os.path.join(out, 'pose_' + q.replace('@', '_') + '.png'); bpy.ops.render.render(write_still=True); print('POSE', q, round(time.time() - t0, 1), 's')
if __name__ == '__main__': main()
