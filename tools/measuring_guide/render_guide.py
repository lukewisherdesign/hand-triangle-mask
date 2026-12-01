"""Renders the generic head for the measuring guide (front, profile, close profile) and writes where each
guide point lands in each picture. Opens the release model and never saves it.

blender -b viewer/hand_mask_face_fit.blend --python render_guide.py -- <out_dir> <panel.py>
"""
import json
import math
import os
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

OUT, PANEL = sys.argv[sys.argv.index('--') + 1:][:2]
os.makedirs(OUT, exist_ok=True)
ns = {'__name__': 'panel'}
exec(compile(open(PANEL, encoding='utf-8').read(), PANEL, 'exec'), ns)

sc = bpy.data.scenes[ns['SCENE']]
bpy.context.window.scene = sc if bpy.context.window else None
head = bpy.data.objects['VIEW_Head_and_Neck']
guides = ns['guide_objects']()
pts = {k: o.matrix_world.translation.copy() for k, o in guides.items()}
values = ns['measure_points'](pts)

# only the head renders
for o in sc.objects:
    o.hide_render = o is not head
head.hide_render = False
for m in head.modifiers:
    m.show_render = m.type not in ('BOOLEAN',)

# clinical clay-skin material
mat = bpy.data.materials.new('GUIDE_skin')
mat.use_nodes = True
bsdf = mat.node_tree.nodes['Principled BSDF']
bsdf.inputs['Base Color'].default_value = (0.74, 0.58, 0.49, 1)
bsdf.inputs['Roughness'].default_value = 0.52
bsdf.inputs['Subsurface Weight'].default_value = 0.12
bsdf.inputs['Subsurface Radius'].default_value = (1.0, 0.45, 0.3)
bsdf.inputs['Subsurface Scale'].default_value = 0.004
bsdf.inputs['Specular IOR Level'].default_value = 0.35
head.data.materials.clear()
head.data.materials.append(mat)
for poly in head.data.polygons:
    poly.use_smooth = True

# world: soft neutral ambient, transparent film
world = bpy.data.worlds.new('GUIDE_world')
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.9, 0.92, 0.95, 1)
world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.12
sc.world = world

bb = [head.matrix_world @ Vector(c) for c in head.bound_box]
lo = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb)))
hi = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
centre = (lo + hi) / 2


def light(name, loc, energy, size):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy, ld.size = energy, size
    ob = bpy.data.objects.new(name, ld)
    sc.collection.objects.link(ob)
    ob.location = loc
    d = centre - Vector(loc)
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


E = float(os.environ.get('GUIDE_EXPOSURE', '1.0'))
light('GUIDE_key', centre + Vector((-0.6, -0.4, 0.45)), 20 * E, 0.5)
light('GUIDE_fill', centre + Vector((0.55, -0.45, 0.05)), 3 * E, 0.9)
light('GUIDE_rim', centre + Vector((0.25, 0.6, 0.35)), 10 * E, 0.5)
light('GUIDE_rim2', centre + Vector((-0.4, 0.5, 0.2)), 6 * E, 0.5)

# the generic head has open, empty eye sockets: seat a plain sculpted eyeball behind each lid opening
dg = bpy.context.evaluated_depsgraph_get()
eye_mat = bpy.data.materials.new('GUIDE_eye')
eye_mat.use_nodes = True
eb = eye_mat.node_tree.nodes['Principled BSDF']
eb.inputs['Base Color'].default_value = (0.72, 0.68, 0.65, 1)
eb.inputs['Roughness'].default_value = 0.35
z_eye = pts['EYE_L'].z
for sx in (1, -1):
    x = sx * 0.0300
    hit_lid = sc.ray_cast(dg, Vector((x, -1.0, z_eye + 0.009)), Vector((0, 1, 0)))
    hit_low = sc.ray_cast(dg, Vector((x, -1.0, z_eye - 0.009)), Vector((0, 1, 0)))
    lid_y = min(h[1].y for h in (hit_lid, hit_low) if h[0])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.0120, segments=64, ring_count=32,
                                         location=(x, lid_y + 0.0120 + 0.0015, z_eye))
    ball = bpy.context.active_object
    ball.name = 'GUIDE_eye_%s' % ('L' if sx > 0 else 'R')
    bpy.ops.object.shade_smooth()
    ball.data.materials.append(eye_mat)
    ball.hide_render = False
    print('eyeball', ball.name, 'lid y', round(lid_y * 1000, 1))

r = sc.render
r.engine = 'CYCLES'
sc.cycles.samples = 128
sc.cycles.use_denoising = True
r.film_transparent = True
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGBA'
sc.view_settings.view_transform = 'AgX'
sc.view_settings.look = 'AgX - Medium High Contrast'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    for kind in ('OPTIX', 'CUDA'):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            if any(d.type == kind for d in prefs.devices):
                for d in prefs.devices:
                    d.use = d.type == kind
                sc.cycles.device = 'GPU'
                print('render device', kind)
                break
        except Exception:
            continue
except Exception as exc:
    print('GPU not used:', exc)

cam_data = bpy.data.cameras.new('GUIDE_cam')
cam_data.type = 'ORTHO'
cam_data.sensor_fit = 'HORIZONTAL'
cam = bpy.data.objects.new('GUIDE_cam', cam_data)
sc.collection.objects.link(cam)
sc.camera = cam

views = {
    # name: (direction the camera looks from, look-at point, ortho width m, resolution)
    'front': (Vector((0, -1, 0)), Vector((centre.x, centre.y, pts['BROW'].z - 0.035)), 0.30, (1500, 1700)),
    'side': (Vector((1, 0, 0)), Vector((centre.x, centre.y + 0.01, pts['BROW'].z - 0.035)), 0.33, (1500, 1600)),
    'close': (Vector((1, 0, 0)), Vector((0, (pts['NOSE_TIP'].y + pts['EYE_L'].y) / 2 + 0.006,
                                         (pts['BROW'].z + pts['NOSE_TIP'].z) / 2 + 0.002)), 0.115, (1200, 1200)),
}
out = {'values_mm': {k: round(v, 1) for k, v in values.items()}, 'views': {}}
for name, (direction, target, width, (w, h)) in views.items():
    cam.location = target + direction * 2.0
    cam.rotation_euler = (-direction).to_track_quat('-Z', 'Y').to_euler()
    cam_data.ortho_scale = width
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    bpy.context.view_layer.update()
    proj = {}
    for k, p in pts.items():
        v = world_to_camera_view(sc, cam, p)
        proj[k] = [round(v.x * w, 1), round((1 - v.y) * h, 1)]
    out['views'][name] = {'size': [w, h], 'px_per_mm': w / (width * 1000.0), 'points': proj}
    r.filepath = os.path.join(OUT, 'head_%s.png' % name)
    bpy.ops.render.render(write_still=True)
    print('rendered', name)

json.dump(out, open(os.path.join(OUT, 'guide_points.json'), 'w'), indent=1)
print('values', out['values_mm'])
print('=== DONE ===')
