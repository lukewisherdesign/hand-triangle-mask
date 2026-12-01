"""Step 4 of the build (after upgrade_measurements.py). Edits the .blend in place; safe to run again.
Usage: blender -b <viewer.blend> --python add_trim_and_smoothing.py -- <panel.py> <readme.md> [--nosave]

Wrist trim: each hand gets a Boolean 'Wrist trim' that removes everything below a plane square to that hand's long
axis. The plane slides along the axis with VIEW_FIT_CONTROL['Wrist_trim_mm'] and reaches the wrist crease at
['Wrist_full_mm']. The plane rides on a pivot parented to the hand that follows the wrist as Wrap bends the hand.

Cut smoothing: the face cutter gets Displace(+S) -> voxel Remesh -> Displace(-S) -> Smooth, driven by
['Cut_smooth_mm']. This bridges hollows and creases (it never makes the recess smaller than the face), then
evens out the surface.
"""
import bpy, bmesh, sys, math
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
PANEL_PY, README = args[0], args[1]
CREASE_MM = {'Left': 41.0, 'Right': 41.0}   # distance along the hand axis from the lowest point of the wrist to where the hand begins
EXTRA_MM = 10.0                              # the slider can go this far past the crease
print('=== TRIM + SMOOTH ===')
sc = bpy.data.scenes['06 - Face fit viewer']
assert bpy.context.scene == sc
ctrl = bpy.data.objects['VIEW_FIT_CONTROL']
C_CUT = bpy.data.collections['VIEW_Cutter_helper']
TRIM, SMOOTH = 'Wrist trim', 'Cut smoothing'

def remove_object(name):
    o = bpy.data.objects.get(name)
    if o:
        data = o.data; bpy.data.objects.remove(o)
        if data and data.users == 0: bpy.data.meshes.remove(data)

def add_driver(owner, path, expr, index=-1, var='value', prop='Wrap_mm'):
    try: owner.driver_remove(path, index)
    except Exception: pass
    f = owner.driver_add(path, index); f.driver.type = 'SCRIPTED'
    v = f.driver.variables.new(); v.name = var; v.type = 'SINGLE_PROP'
    v.targets[0].id = ctrl; v.targets[0].data_path = '["%s"]' % prop
    f.driver.expression = expr
    return f

# ------------------------------------------------------------------ controls
full = max(CREASE_MM.values())
ctrl['Wrist_full_mm'] = float(full)
if 'Wrist_trim_mm' not in ctrl: ctrl['Wrist_trim_mm'] = 0.0
if 'Cut_smooth_mm' not in ctrl: ctrl['Cut_smooth_mm'] = 0.0
ctrl.id_properties_ui('Wrist_trim_mm').update(min=0.0, max=full + EXTRA_MM, soft_min=0.0, soft_max=full + EXTRA_MM, precision=1, step=100,
    description='Cuts the wrist back, square to the wrist, by this many mm. %.0f mm removes the whole wrist' % full)
ctrl.id_properties_ui('Cut_smooth_mm').update(min=0.0, max=12.0, soft_min=0.0, soft_max=12.0, precision=1, step=50,
    description='Smooths the face recess: bridges hollows and creases up to about twice this wide (mm). Never makes the recess smaller than the face')

# ------------------------------------------------------------------ wrist trim
saved_wrap, saved_trim = float(ctrl['Wrap_mm']), float(ctrl['Wrist_trim_mm'])
hands = {s: bpy.data.objects['VIEW_%s_Hand' % s] for s in ('Left', 'Right')}
for side, hand in hands.items():
    for nm in ('VIEW_Wrist_%s_cutter' % side, 'VIEW_Wrist_%s_pivot' % side): remove_object(nm)
    if TRIM in hand.modifiers: hand.modifiers.remove(hand.modifiers[TRIM])
state = {h: h.modifiers['Face recess PREVIEW'].show_viewport for h in hands.values()}
for h in hands.values(): h.modifiers['Face recess PREVIEW'].show_viewport = False

def local_coords(hand, wrap):
    ctrl['Wrap_mm'] = wrap; ctrl.update_tag(); bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get(); dg.update()
    ev = hand.evaluated_get(dg); m = ev.to_mesh()
    co = np.empty(len(m.vertices) * 3); m.vertices.foreach_get('co', co); ev.to_mesh_clear()
    return co.reshape(-1, 3)

def rigid(base, q):   # best rotation taking base (about its centroid) onto q
    pc, qc = base.mean(0), q.mean(0)
    U, S, Vt = np.linalg.svd((base - pc).T @ (q - qc))
    R = Vt.T @ np.diag([1, 1, np.sign(np.linalg.det(Vt.T @ U.T))]) @ U.T
    ang = math.acos(max(-1.0, min(1.0, (np.trace(R) - 1) / 2)))
    ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    return ang, ax / (np.linalg.norm(ax) + 1e-12), qc - pc

box_me = bpy.data.meshes.get('VIEW_Wrist_cutter_mesh')
if box_me is None:
    box_me = bpy.data.meshes.new('VIEW_Wrist_cutter_mesh'); b = bmesh.new()
    bmesh.ops.create_cube(b, size=1.0)
    for v in b.verts: v.co.x *= 0.6; v.co.y *= 0.6; v.co.z = (v.co.z - 0.5) * 0.6    # top face at z = 0, body below
    b.to_mesh(box_me); b.free()

for side, hand in hands.items():
    co = local_coords(hand, 0.0)
    c = co.mean(0)
    w, v = np.linalg.eigh(np.cov((co - c).T))
    a = v[:, 2]; a = a if a[2] > 0 else -a               # long axis of the hand, pointing wrist -> fingertips
    s = (co - c) @ a; s_min = s.min()
    idx = np.where(s < s_min + 0.050)[0]                 # wrist region
    pc = co[idx].mean(0)
    fits = {wr: rigid(co[idx], local_coords(hand, wr)[idx]) for wr in (15.0, 30.0, 45.0)}
    axis = fits[30.0][1]
    sign = 1.0
    A =np.array([[15.0, 225.0], [30.0, 900.0], [45.0, 2025.0]])
    k1, k2 = np.linalg.lstsq(A, np.array([sign * fits[wr][0] for wr in (15.0, 30.0, 45.0)]), rcond=None)[0]   # radians = k1*w + k2*w^2
    shift = fits[45.0][2] / 45.0                         # metres per mm of wrap
    print(side, 'axis', np.round(a, 3), 'tilt %.1f deg' % math.degrees(math.acos(a[2])), 'wrap rotation deg at 15/30/45',
          [round(math.degrees(k1 * x + k2 * x * x), 2) for x in (15, 30, 45)], 'measured', [round(math.degrees(fits[x][0]), 2) for x in (15.0, 30.0, 45.0)],
          'about', np.round(axis, 3), 'shift per mm wrap', np.round(shift * 1000, 3))
    pivot = bpy.data.objects.new('VIEW_Wrist_%s_pivot' % side, None); C_CUT.objects.link(pivot)
    pivot.parent = hand; pivot.empty_display_size = 0.005; pivot.hide_viewport = True; pivot.hide_select = True
    pivot.rotation_mode = 'AXIS_ANGLE'; pivot.rotation_axis_angle = (0.0, float(axis[0]), float(axis[1]), float(axis[2]))
    pivot.location = Vector(pc)
    for i in range(3):
        add_driver(pivot, 'location', '%.9f + value * %.9f' % (pc[i], shift[i]), i)
    add_driver(pivot, 'rotation_axis_angle', 'value * %.9f + value * value * %.9f' % (k1, k2), 0)
    box = bpy.data.objects.new('VIEW_Wrist_%s_cutter' % side, box_me); C_CUT.objects.link(box)
    box.parent = pivot; box.rotation_mode = 'QUATERNION'; box.rotation_quaternion = Vector(a).to_track_quat('Z', 'Y')
    box.display_type = 'WIRE'; box.hide_render = True; box.hide_select = True; box.hide_viewport = True
    # plane position along the axis, measured from the pivot: the crease when trim = full
    s_crease = (c - pc) @ a + s_min + CREASE_MM[side] / 1000.0
    start = s_crease - full / 1000.0
    assert start <= (c - pc) @ a + s_min + 1e-9, 'plane would start inside the hand'
    for i in range(3):
        add_driver(box, 'location', '%.9f + value * %.9f' % (a[i] * start, a[i] / 1000.0), i, prop='Wrist_trim_mm')
    box['note'] = 'Helper: everything below the top face of this box is removed from the hand by the Wrist trim Boolean.'
    mod = hand.modifiers.new(TRIM, 'BOOLEAN'); mod.operation = 'DIFFERENCE'; mod.object = box; mod.solver = hand.modifiers['Face recess PREVIEW'].solver
    hand.modifiers.move(len(hand.modifiers) - 1, list(hand.modifiers).index(hand.modifiers['Face recess PREVIEW']))
    for path in ('modifiers["%s"].show_viewport' % TRIM, 'modifiers["%s"].show_render' % TRIM):
        add_driver(hand, path, 'value > 0.05', prop='Wrist_trim_mm')
    print(side, 'modifiers', [m.name for m in hand.modifiers], 'wrist end to crease mm', CREASE_MM[side])
ctrl['Wrap_mm'] = saved_wrap; ctrl['Wrist_trim_mm'] = saved_trim; ctrl.update_tag()
for h, st in state.items(): h.modifiers['Face recess PREVIEW'].show_viewport = st

# ------------------------------------------------------------------ cut smoothing
cutter = bpy.data.objects['VIEW_Face_Cutter']
SMOOTH_MODS = ('Smoothing 1 - grow', 'Smoothing 2 - rebuild', 'Smoothing 3 - shrink back', 'Smoothing 4 - even out', 'Smoothing 5 - refine')
for nm in SMOOTH_MODS:
    if nm in cutter.modifiers: cutter.modifiers.remove(cutter.modifiers[nm])
m1 = cutter.modifiers.new('Smoothing 1 - grow', 'DISPLACE'); m1.direction = 'NORMAL'; m1.mid_level = 0.0
m2 = cutter.modifiers.new('Smoothing 2 - rebuild', 'REMESH'); m2.mode = 'VOXEL'; m2.voxel_size = 0.002; m2.use_smooth_shade = True
m3 = cutter.modifiers.new('Smoothing 3 - shrink back', 'DISPLACE'); m3.direction = 'NORMAL'; m3.mid_level = 0.0
m4 = cutter.modifiers.new('Smoothing 4 - even out', 'SMOOTH'); m4.factor = 0.5; m4.iterations = 0
m5 = cutter.modifiers.new('Smoothing 5 - refine', 'SUBSURF'); m5.levels = 1; m5.render_levels = 1   # finer facets -> cleaner cut edge
for want, nm in enumerate(SMOOTH_MODS):   # put them, in order, in front of the padding-gap offset
    cutter.modifiers.move(list(cutter.modifiers).index(cutter.modifiers[nm]), want)
add_driver(cutter, 'modifiers["Smoothing 1 - grow"].strength', 'value / 1000.0', prop='Cut_smooth_mm')
add_driver(cutter, 'modifiers["Smoothing 3 - shrink back"].strength', 'min(0.0, -(value - 0.6) / 1000.0)', prop='Cut_smooth_mm')   # 0.6 mm kept back to offset the shrink of step 4
add_driver(cutter, 'modifiers["Smoothing 4 - even out"].iterations', 'value * 2.0', prop='Cut_smooth_mm')
for nm in SMOOTH_MODS:
    for p in ('show_viewport', 'show_render'):
        add_driver(cutter, 'modifiers["%s"].%s' % (nm, p), 'value > 0.05', prop='Cut_smooth_mm')
print('cutter modifiers', [m.name for m in cutter.modifiers])

for name, path in (('fit_viewer_panel.py', PANEL_PY), ('START HERE - face fit viewer', README)):
    t = bpy.data.texts.get(name) or bpy.data.texts.new(name); t.clear(); t.write(open(path, encoding='utf-8').read())
bpy.context.view_layer.update()
if '--nosave' not in args:
    bpy.ops.wm.save_mainfile(); print('saved')
print('=== END ===')
