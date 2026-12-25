"""Where he is in the breakdown pictures: white is he, black is the ground. process_pictures.mjs evens out the ground only.
blender -b scripts/blend/miso_v3.blend --python scripts/build/making_mask.py -- OUT [size]"""
import sys, os
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import bpy
import pose, lookdev, battery
a = sys.argv[sys.argv.index('--') + 1:]; out = os.path.abspath(a[0]); size = int(a[1]) if len(a) > 1 else 1440; s = bpy.context.scene
toy = pose.Toy(); battery.strike(toy, 'settled'); piv, cam = lookdev.stage(s, '#E2D7BF'); lookdev.engine(s, 'cycles', 16); r = s.render; r.resolution_x = r.resolution_y = size
battery.frame(cam, piv, (-.42, -.90, .26), (.045, 0, .475), 1.14)
bpy.data.objects['sweep'].hide_render = True; r.film_transparent = True; r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGBA'
r.filepath = os.path.join(out, 'mask', 'break-mask.png'); bpy.ops.render.render(write_still=True); print('MADE break-mask')
