"""Render one frame of a .blend to a PNG:  blender -b file.blend --python blender/render_still.py -- <frame> <out.png> [percent] [samples]"""
import bpy
import sys

a = sys.argv[sys.argv.index("--") + 1:]
sc = bpy.context.scene
sc.frame_set(int(a[0]))
sc.render.resolution_percentage = int(a[2]) if len(a) > 2 else 50
try:
    sc.eevee.taa_render_samples = int(a[3]) if len(a) > 3 else 16
except Exception:
    pass
sc.render.image_settings.file_format = "PNG"
sc.render.filepath = a[1]
bpy.ops.render.render(write_still=True)
print("OK: still ->", a[1])
