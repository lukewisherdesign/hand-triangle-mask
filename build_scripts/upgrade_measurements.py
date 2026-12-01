"""Step 3 of the build (after build_scene06.py and calibrate_head.py). Edits the .blend in place; safe to run again.
Usage: blender -b <viewer.blend> --python upgrade_measurements.py -- <panel.py> <readme.md> [--nosave]

- Re-places the guide points on the GENERIC head to follow the measurement diagram, adds the extra points,
  and stores each point's generic position on the point ('generic_location').
- Adds / updates VIEW_MEASUREMENTS (the numbers shown as boxes in the sidebar). Existing numbers are kept.
- Calls resize_head() from the panel, the same code the sidebar button runs.
"""
import bpy, bmesh, sys, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree

args = sys.argv[sys.argv.index('--') + 1:]
PANEL_PY, README = args[0], args[1]
# Any measurement the file does not already hold starts as a placeholder equal to the generic head's own value.
RANGES = {'Cheekbone_width_mm': (90, 200), 'Temple_width_mm': (80, 200), 'Eye_socket_width_mm': (70, 160), 'Face_height_mm': (80, 200),
          'Nose_projection_mm': (10, 60), 'Head_width_mm': (110, 200), 'Head_depth_mm': (150, 260),
          'Nose_bridge_depth_mm': (8, 50), 'Socket_setback_mm': (5, 50), 'Brow_to_nose_tip_mm': (35, 95)}
TIPS = {'Cheekbone_width_mm': 'Widest part of the cheekbones, straight across', 'Temple_width_mm': 'Between the temples at eyebrow height',
        'Eye_socket_width_mm': 'Between the outer bony edges of the two eye sockets, level with the eye corners',
        'Face_height_mm': 'Brow line between the eyebrows down to the bottom of the chin',
        'Nose_projection_mm': 'Nose tip forward of the cheek beside the base of the nose',
        'Head_width_mm': 'Widest part of the head, just above the ears', 'Head_depth_mm': 'Between the eyebrows straight back to the back of the head',
        'Nose_bridge_depth_mm': 'Front to back: nose tip back to the dip of the nose bridge between the eyes',
        'Socket_setback_mm': 'Front to back: from the brow between the eyebrows back to the outer bony edge of the eye socket',
        'Brow_to_nose_tip_mm': 'Straight down: brow line between the eyebrows to the level of the nose tip'}
print('=== UPGRADE ===')
ns = {'__name__': 'panel'}
exec(compile(open(PANEL_PY, encoding='utf-8').read(), PANEL_PY, 'exec'), ns)
sc = bpy.data.scenes['06 - Face fit viewer']
assert bpy.context.scene == sc, 'file must open on scene 06'
head = bpy.data.objects['VIEW_Head_and_Neck']
generic = bpy.data.meshes[ns['GENERIC']]
C_LM = bpy.data.collections['VIEW_Landmarks']; C_CTRL = bpy.data.collections['VIEW_Controls']

bm = bmesh.new(); bm.from_mesh(generic)
bvh = BVHTree.FromBMesh(bm); verts = [v.co.copy() for v in bm.verts]; bm.free()
def cast(origin, direction):
    hit = bvh.ray_cast(Vector(origin), Vector(direction)); assert hit[0] is not None, ('ray missed', origin); return hit[0]
front = lambda x, z: cast((x, -1.0, z), (0, 1, 0))
side = lambda y, z: cast((1.0, y, z), (-1, 0, 0))
EYE_Z = 1.5525
nose = min((p for p in verts if abs(p.x) < 0.01 and 1.49 < p.z < 1.56), key=lambda p: p.y)
left = {'EYE': front(0.050, EYE_Z),                 # outer bony edge of the eye socket, about 7 mm outside the eye corner
        'TEMPLE': side(-0.090, EYE_Z + 0.020),      # flat side of the forehead at eyebrow height
        'CHEEK': side(-0.060, EYE_Z - 0.020),       # widest part of the cheekbone, in front of the ear
        'HEAD': side(-0.045, EYE_Z + 0.015),        # widest part of the head, just above the ear
        'NOSE_CHEEK': front(0.028, nose.z - 0.0045)}
bridge = max((front(0.0, EYE_Z + dz / 1000.0) for dz in range(-12, 16)), key=lambda p: p.y)   # deepest point of the nose bridge
pts = {'BROW': Vector((0.0, front(0.0, EYE_Z + 0.020).y, EYE_Z + 0.020)),      # brow line between the eyebrows
       'CHIN': Vector((0.0, -0.125, cast((0.0, -0.125, 1.30), (0, 0, 1)).z)),   # bottom of the chin
       'NOSE_TIP': Vector((0.0, nose.y, nose.z)),
       'NASION': Vector((0.0, bridge.y, bridge.z)),
       'HEAD_BACK': Vector((0.0, cast((0.0, 1.0, EYE_Z + 0.030), (0, -1, 0)).y, EYE_Z + 0.030))}
for k, p in left.items():   # wearer left = +X; right side mirrored so each pair is exactly symmetric
    pts[k + '_L'] = p.copy(); pts[k + '_R'] = Vector((-p.x, p.y, p.z))
base = ns['measure_points'](pts)
print('generic measures', {k: round(v, 1) for k, v in base.items()})

NEW = {'HEAD': (6, 'Head width', (0.95, 0.50, 0.10, 1)), 'HEAD_BACK': (7, 'Head back', (0.85, 0.85, 0.85, 1)),
       'NASION': (8, 'Nose bridge', (0.10, 0.85, 0.85, 1))}
RENAME = {'EYE_L': '3 Eye socket edge L', 'EYE_R': '3 Eye socket edge R'}
existing = ns['guide_objects']()
def sphere_mesh(num, rgba):
    name = 'VIEW_guide_point_%d' % num
    if name in bpy.data.meshes: return bpy.data.meshes[name]
    m = bpy.data.meshes.new(name); b = bmesh.new()
    bmesh.ops.create_uvsphere(b, u_segments=16, v_segments=8, radius=0.003); b.to_mesh(m); b.free()
    for p in m.polygons: p.use_smooth = True
    mat = bpy.data.materials.new('VIEW_guide_%d_material' % num); mat.diffuse_color = rgba; m.materials.append(mat); return m
for code, p in pts.items():
    o = existing.get(code)
    if o is None:
        prefix = code[:-2] if code[-2:] in ('_L', '_R') else code
        num, label, rgba = NEW[prefix]
        o = bpy.data.objects.new('%d %s%s' % (num, label, {'_L': ' L', '_R': ' R'}.get(code[-2:], '') if prefix != code else ''), sphere_mesh(num, rgba))
        C_LM.objects.link(o); o['landmark'] = code; o.color = rgba; o.show_name = False
        o.lock_rotation = (True, True, True); o.lock_scale = (True, True, True)
    if code in RENAME: o.name = RENAME[code]
    o['generic_location'] = [p.x, p.y, p.z]
assert len(ns['guide_objects']()) == 15, len(ns['guide_objects']())

mobj = bpy.data.objects.get(ns['MEAS_OBJ'])
if mobj is None:
    mobj = bpy.data.objects.new(ns['MEAS_OBJ'], None); C_CTRL.objects.link(mobj)
    mobj.hide_viewport = True; mobj.hide_render = True; mobj.hide_select = True
try: estimates = json.loads(mobj['estimates_json'])
except Exception: estimates = {}
for key in RANGES:
    if key not in mobj:
        estimates[key] = round(base[key], 1); mobj[key] = estimates[key]
mobj['estimates_json'] = json.dumps(estimates)
print('estimates', estimates)
if 'Outer_eye_width_mm' in mobj: del mobj['Outer_eye_width_mm']   # replaced by the eye-socket width
for key in RANGES:
    lo, hi = RANGES[key]
    mobj.id_properties_ui(key).update(min=float(lo), max=float(hi), soft_min=float(lo), soft_max=float(hi), precision=1, step=50, description=TIPS[key] + ' (mm)')
for owner, key in ((sc, 'measured_mm'), (sc, 'generic_mm'), (head, 'calibration_json')):
    if key in owner: del owner[key]

info = ns['resize_head'](bpy.context)
print('ratios', {k: round(v, 3) for k, v in info['ratio'].items()})
print('scales', {k: (round(v, 3) if isinstance(v, float) else v) for k, v in info.items() if k != 'ratio'})
print('typed ', ns['typed_measurements']())
print('model ', {k: round(v, 2) for k, v in ns['model_measurements']().items()}, 'in sync', ns['in_sync']())
bm = bmesh.new(); bm.from_mesh(head.data)
assert all(e.is_manifold for e in bm.edges), 'head no longer closed'
lo = [min(v.co[i] for v in bm.verts) for i in range(3)]; hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
print('head box mm', [round((hi[i] - lo[i]) * 1000) for i in range(3)], 'volume L %.2f' % (bm.calc_volume() * 1000), 'top z', round(hi[2] * 1000, 1), 'nose tip', [round(c * 1000, 1) for c in ns['guide_objects']()['NOSE_TIP'].location])
bm.free()
print('cutter verts', len(bpy.data.objects['VIEW_Face_Cutter'].data.vertices))
for name, path in (('fit_viewer_panel.py', PANEL_PY), ('START HERE - face fit viewer', README)):
    t = bpy.data.texts.get(name) or bpy.data.texts.new(name); t.clear(); t.write(open(path, encoding='utf-8').read())
if '--nosave' not in args:
    bpy.ops.wm.save_mainfile(); print('saved')
print('=== END ===')
