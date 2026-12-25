"""The path-traced plates of the site and the release. blender -b scripts/blend/miso_v3.blend --python scripts/build/plates.py -- OUTDIR name[,name]|all [scale] [samples]
Every picture is saved as soon as it is done; one that exists already is skipped, so an interrupted run goes on where it stopped (delete a picture to make it again)."""
import sys, os, math, time
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy
from mathutils import Vector
import anim, lookdev, pose
# name: moment (clip@frame or pose), direction to the camera, point looked at, height of the picture in toy heights, width and height in pixels, edition, ground (own = that of the edition)
H, F, B = (-.42, -.90, .315), (-.10, -1, .16), (.62, .77, .29)
JOBS = {
    'matter-dip': ('Soak@0', (-.30, -1, .16), (-.055, -.20, .455), .26, 2400, 1350, 'soak', 'own'),
    'matter-rim': ('Soak@0', (-.62, -.80, .42), (-.185, -.235, .315), .26, 1800, 1500, 'soak', 'own'),
    'matter-broth': ('Soak@0', (-.9, -.35, .66), (.095, -.205, .262), .37, 1800, 1800, 'soak', 'own'),
    'matter-cord': ('Soak@0', (-.35, -.90, .22), (.29, -.04, .72), .36, 1500, 1800, 'soak', 'own'),
    'making-final': ('Soak@0', H, (.045, 0, .468), 1.22, 1440, 1800, 'soak', 'own'),
    'plate-visitor': ('Soak@90', (-.42, -.90, .20), (.03, 0, .47), 1.10, 2400, 1500, 'soak', 'own'),
    'plate-sunk': ('Sink@60', (-.30, -.95, .26), (.055, 0, .44), 1.18, 1500, 1800, 'soak', 'own'),
    'plate-back': ('Soak@0', B, (.03, 0, .47), 1.16, 1500, 1800, 'soak', 'own'),
    'plate-garlic': ('Closer@72', H, (.04, -.02, .455), 1.26, 2100, 1500, 'black-garlic', 'own'),
    'plate-offer': ('Serve@56', (-.36, -.92, .24), (.02, -.10, .46), 1.02, 1500, 1500, 'soak', 'own'),
    'plate-white': ('Rock@70', H, (.045, 0, .468), 1.18, 1500, 1800, 'white-miso', 'own'),
    'plate-startled': ('Startle@13', H, (.045, 0, .52), 1.30, 1500, 1800, 'soak', 'own'),
    'plate-bisque': ('Greet@40', (-.38, -.92, .22), (.04, 0, .47), 1.14, 2100, 1500, 'bisque', 'own'),
    'plate-edamame': ('Dip@50', H, (.045, 0, .468), 1.20, 1500, 1800, 'edamame', 'own'),
}
def sheen(s, at, d, power):
    """One soft window behind the soup, where its surface mirrors it into the camera. Without it a close view from above shows a liquid as if it were matt."""
    o = bpy.data.objects.get('sheen')
    if o is None: l = bpy.data.lights.new('sheen', 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.color = 1.3, .35, (1, .95, .86); o = bpy.data.objects.new('sheen', l); s.collection.objects.link(o)
    o.data.energy = power; o.hide_render = not power; o.location = at + Vector((-d.x, -d.y, d.z)) * 1.7; o.rotation_euler = (at - o.location).to_track_quat('-Z', 'Y').to_euler()
def main():
    a = sys.argv[sys.argv.index('--') + 1:]; out = a[0]; names = list(JOBS) if a[1] == 'all' else a[1].split(','); k = float(a[2]) if len(a) > 2 else 1.; n = int(a[3]) if len(a) > 3 else 160; os.makedirs(out, exist_ok=True); s = bpy.context.scene; toy = pose.Toy(); worn = piv = cam = None
    for name in names:
        when, d, t, h, w, hp, ed, gr = JOBS[name]; path = os.path.join(out, name + '.png')
        if os.path.exists(path): print('PLATE', name, 'exists'); continue
        E = lookdev.EDITIONS[ed]
        if piv is None: piv, cam = lookdev.stage(s, E['ground'] if gr == 'own' else lookdev.GROUNDS[gr]); lookdev.engine(s, 'cycles', n)
        lookdev.ground(E['ground'] if gr == 'own' else lookdev.GROUNDS[gr]); ed == worn or lookdev.assign(lookdev.materials(E)); worn = ed         # a new set replaces the one before
        if '@' in when: c, f = when.split('@'); anim.assign(toy.arm, bpy.data.actions[c]); s.frame_set(int(f))
        else: toy.arm.animation_data and setattr(toy.arm.animation_data, 'action', None); toy.neutral(); pose.POSES[when](toy)
        toy.arm.update_tag(); bpy.context.view_layer.update(); d = Vector(d).normalized(); cam.data.type = 'PERSP'; cam.data.sensor_fit = 'VERTICAL'; cam.data.sensor_height = 24; cam.data.lens = 85; cam.data.clip_start = .02
        cam.location = Vector(t) + d * (h * 85 / 24); cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler(); piv.rotation_euler[2] = math.atan2(d.x, -d.y)
        sheen(s, Vector(t), d, 8. if name == 'matter-broth' else 0.)
        r = s.render; r.resolution_x, r.resolution_y, r.resolution_percentage = int(w * k), int(hp * k), 100; r.image_settings.file_format = 'PNG'; r.filepath = path; t0 = time.time(); bpy.ops.render.render(write_still=True); print('PLATE', name, round(time.time() - t0, 1), 's')
if __name__ == '__main__': main()
