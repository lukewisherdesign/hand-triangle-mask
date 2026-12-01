"""Builds '06 - Face fit viewer' from scene 05 and saves a NEW .blend (source file untouched).
Usage: blender -b source.blend --python build_scene06.py -- <output.blend> <panel.py> <readme.md>
"""
import bpy, bmesh, sys, math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

args = sys.argv[sys.argv.index('--') + 1:]
OUT_BLEND, PANEL_PY, README = args[0], args[1], args[2]
SRC = bpy.data.scenes['05 - Angled split and thumb handles']
NAME = '06 - Face fit viewer'
NECK_Z = 1.400
VOXEL = 0.002
print('=== BUILD ===')
assert NAME not in bpy.data.scenes

sc = bpy.data.scenes.new(NAME)
for attr in ('system', 'scale_length', 'length_unit'):
    setattr(sc.unit_settings, attr, getattr(SRC.unit_settings, attr))

def coll(name):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); return c
C_MODEL = coll('VIEW_Model'); C_LM = coll('VIEW_Landmarks'); C_CTRL = coll('VIEW_Controls'); C_CUT = coll('VIEW_Cutter_helper')

def material(name, rgba):
    m = bpy.data.materials.new(name); m.diffuse_color = rgba
    return m
M_HEAD = material('VIEW_Head_material', (0.80, 0.62, 0.52, 1.0))
M_HAND = material('VIEW_Hand_material', (0.78, 0.80, 0.84, 1.0))

# ---------- head and neck only ----------
src_head = bpy.data.objects['AFIT_Generic_Human_UNCALIBRATED']
dg = bpy.context.evaluated_depsgraph_get()
me = bpy.data.meshes.new_from_object(src_head.evaluated_get(dg))
me.name = 'VIEW_Head_and_Neck_mesh'
bm = bmesh.new(); bm.from_mesh(me)
bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(0, 0, NECK_Z), plane_no=(0, 0, 1), clear_inner=True)
for f in bm.faces: f.smooth = True
rim = [e for e in bm.edges if e.is_boundary]
before = set(bm.faces)
bmesh.ops.holes_fill(bm, edges=rim, sides=0)
for f in set(bm.faces) - before: f.smooth = False      # flat neck cap
for e in rim: e.smooth = False                         # crisp edge where the neck was trimmed
bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
print('neck rim edges', len(rim), 'min z', min(v.co.z for v in bm.verts))
assert not any(e.is_boundary for e in bm.edges), 'head not closed'
assert all(e.is_manifold for e in bm.edges), 'head not manifold'
bvh = BVHTree.FromBMesh(bm)
verts = [v.co.copy() for v in bm.verts]
bm.to_mesh(me); bm.free()
head = bpy.data.objects.new('VIEW_Head_and_Neck', me); C_MODEL.objects.link(head)
me.materials.append(M_HEAD)
while head.vertex_groups: head.vertex_groups.remove(head.vertex_groups[0])
head['calibration_status'] = 'Generic MPFB head, NOT calibrated to the wearer. Trimmed at neck (z=%.0f mm).' % (NECK_Z * 1000)
head.hide_select = True
print('head verts', len(me.vertices))

# ---------- cutter: voxel copy of head + live outward offset ----------
tmp = bpy.data.objects.new('tmp_cut', me.copy()); bpy.context.scene.collection.objects.link(tmp)
rm = tmp.modifiers.new('vox', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = VOXEL; rm.use_smooth_shade = True
# a brand-new scene has no depsgraph yet, so evaluate the temporary object in the current scene
dg2 = bpy.context.evaluated_depsgraph_get(); dg2.update()
cut_me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg2)); cut_me.name = 'VIEW_Face_Cutter_mesh'
old = tmp.data; bpy.data.objects.remove(tmp); bpy.data.meshes.remove(old)
cutter = bpy.data.objects.new('VIEW_Face_Cutter', cut_me); C_CUT.objects.link(cutter)
print('cutter verts', len(cut_me.vertices))
assert len(cut_me.vertices) > 20000, 'voxel remesh did not run'
cutter.display_type = 'WIRE'; cutter.hide_render = True; cutter.hide_select = True; cutter.hide_viewport = True
cutter['note'] = 'Helper: voxel copy of the head, pushed outward by Clearance_mm. Subtracted from the hands by the Boolean preview.'

# ---------- controls ----------
src_ctrl = bpy.data.objects['FIT_CONTROL']
ctrl = bpy.data.objects.new('VIEW_FIT_CONTROL', None); C_CTRL.objects.link(ctrl)
ctrl.location = src_ctrl.location; ctrl.empty_display_size = 0.01
for key, lo, hi, desc in (('Wrap_mm', 0.0, 45.0, 'Wraps both hands back around the face (mm).'),
                          ('Nest_mm', -20.0, 60.0, 'Moves both hands toward the face (mm).')):
    ctrl[key] = float(src_ctrl[key])
    try:
        d = src_ctrl.id_properties_ui(key).as_dict(); lo, hi = d.get('min', lo), d.get('max', hi)
    except Exception: pass
    ctrl.id_properties_ui(key).update(min=lo, max=hi, soft_min=lo, soft_max=hi, description=desc)
    print(key, ctrl[key], lo, hi)
ctrl['Clearance_mm'] = 5.0
ctrl.id_properties_ui('Clearance_mm').update(min=0.0, max=15.0, soft_min=0.0, soft_max=15.0,
    description='Gap between face and mask, per surface, in mm. Allow for the compressed thickness of any padding. Does not move the hands.')

dm = cutter.modifiers.new('Padding gap offset', 'DISPLACE'); dm.direction = 'NORMAL'; dm.mid_level = 0.0
fc = dm.driver_add('strength'); fc.driver.type = 'SCRIPTED'
v = fc.driver.variables.new(); v.name = 'value'; v.type = 'SINGLE_PROP'
v.targets[0].id = ctrl; v.targets[0].data_path = '["Clearance_mm"]'
fc.driver.expression = 'value / 1000.0'

def retarget(anim, mapping):
    n = 0
    if not anim: return 0
    for f in anim.drivers:
        for var in f.driver.variables:
            for t in var.targets:
                if t.id in mapping: t.id = mapping[t.id]; n += 1
        f.driver.expression = f.driver.expression  # force recompile
    return n

# ---------- hands (independent copies; scene 05 is left alone) ----------
solver = 'MANIFOLD' if 'MANIFOLD' in bpy.types.BooleanModifier.bl_rna.properties['solver'].enum_items.keys() else 'EXACT'
print('boolean solver', solver)
for side in ('Left', 'Right'):
    s_hand = bpy.data.objects['05_%s_Hand' % side]
    s_anchor = bpy.data.objects['Thumb_%s_rest_anchor' % side]
    s_drag = bpy.data.objects['THUMB_%s_DRAG' % side]
    anchor = s_anchor.copy(); anchor.name = 'VIEW_Thumb_%s_rest_anchor' % side; C_CTRL.objects.link(anchor)
    drag = s_drag.copy(); drag.name = 'VIEW_THUMB_%s_DRAG' % side; C_CTRL.objects.link(drag)
    drag.show_name = False; anchor.show_name = False
    drag.parent = anchor; drag.matrix_parent_inverse = s_drag.matrix_parent_inverse.copy()
    hand = s_hand.copy(); hand.data = s_hand.data.copy(); hand.name = 'VIEW_%s_Hand' % side; hand.data.name = 'VIEW_%s_Hand_mesh' % side
    C_MODEL.objects.link(hand)
    mapping = {src_ctrl: ctrl}
    n = retarget(anchor.animation_data, mapping) + retarget(hand.animation_data, mapping)
    key = hand.data.shape_keys
    assert key is not s_hand.data.shape_keys, 'shape keys were not copied'
    if not (key.animation_data and key.animation_data.drivers):
        kb = key.key_blocks['Hand wrap driven by FIT_CONTROL']
        f = kb.driver_add('value'); f.driver.type = 'SCRIPTED'
        var = f.driver.variables.new(); var.name = 'value'; var.type = 'SINGLE_PROP'
        var.targets[0].id = ctrl; var.targets[0].data_path = '["Wrap_mm"]'; f.driver.expression = 'value / 15.0'; n += 1
    else:
        n += retarget(key.animation_data, mapping)
    print(side, 'drivers retargeted', n, 'shape key', key.name)
    hook = hand.modifiers['Thumb tip control - smooth falloff']; hook.object = drag
    b = hand.modifiers.new('Face recess PREVIEW', 'BOOLEAN'); b.operation = 'DIFFERENCE'; b.object = cutter; b.solver = solver
    b.show_viewport = False; b.show_render = False
    hand.data.materials.clear(); hand.data.materials.append(M_HAND)
    hand.display_bounds_type = 'BOX'
    hand['thumb_control'] = drag.name

# ---------- 11 provisional guide points ----------
def front(x, z):
    hit = bvh.ray_cast(Vector((x, -1.0, z)), Vector((0, 1, 0)))
    assert hit[0] is not None, ('front ray missed', x, z); return hit[0]
def lateral(sign, y, z):
    hit = bvh.ray_cast(Vector((sign * 1.0, y, z)), Vector((-sign, 0, 0)))
    assert hit[0] is not None, ('side ray missed', y, z); return hit[0]
nose = min((p for p in verts if abs(p.x) < 0.01 and 1.49 < p.z < 1.56), key=lambda p: p.y)
chin = min((p for p in verts if abs(p.x) < 0.002 and 1.42 < p.z < 1.49 and p.y < -0.09), key=lambda p: p.y * 0.7071 + p.z * 0.7071)
EYE_X, EYE_Z, BROW_Z = 0.0440, 1.5525, 1.5660
pts = {'BROW': front(0.0, BROW_Z), 'CHIN': Vector((0.0, chin.y, chin.z)), 'NOSE_TIP': Vector((0.0, nose.y, nose.z))}
for sign, s in ((1, 'L'), (-1, 'R')):   # wearer left = +X
    eye = front(sign * EYE_X, EYE_Z); pts['EYE_' + s] = eye
    pts['TEMPLE_' + s] = lateral(sign, eye.y + 0.012, BROW_Z)
    pts['CHEEK_' + s] = lateral(sign, eye.y + 0.010, EYE_Z - 0.020)
    # cheek beside the base of the nose, where a card laid across the face would rest
    pts['NOSE_CHEEK_' + s] = front(sign * 0.028, nose.z - 0.0045)
GROUPS = {  # code prefix -> (number, label, colour)
    'CHEEK': (1, 'Cheekbone', (0.10, 0.60, 0.95, 1)), 'TEMPLE': (2, 'Temple', (0.50, 0.25, 0.90, 1)),
    'EYE': (3, 'Outer eye', (0.15, 0.75, 0.25, 1)), 'BROW': (4, 'Brow centre', (0.98, 0.78, 0.05, 1)),
    'CHIN': (4, 'Chin bottom', (0.98, 0.78, 0.05, 1)), 'NOSE_TIP': (5, 'Nose tip', (0.95, 0.20, 0.50, 1)),
    'NOSE_CHEEK': (5, 'Cheek plane', (0.95, 0.20, 0.50, 1))}
meshes = {}
def sphere_mesh(num, rgba):
    if num in meshes: return meshes[num]
    m = bpy.data.meshes.new('VIEW_guide_point_%d' % num); b = bmesh.new()
    bmesh.ops.create_uvsphere(b, u_segments=16, v_segments=8, radius=0.003); b.to_mesh(m); b.free()
    for p in m.polygons: p.use_smooth = True
    m.materials.append(material('VIEW_guide_%d_material' % num, rgba)); meshes[num] = m; return m
for code, p in pts.items():
    prefix = code[:-2] if code[-2:] in ('_L', '_R') else code
    num, label, rgba = GROUPS[prefix]
    side = {'_L': ' L', '_R': ' R'}.get(code[-2:], '') if prefix != code else ''
    o = bpy.data.objects.new('%d %s%s' % (num, label, side), sphere_mesh(num, rgba)); C_LM.objects.link(o)
    o.location = p; o['landmark'] = code; o.color = rgba; o.show_name = False
    o.lock_rotation = (True, True, True); o.lock_scale = (True, True, True)
    print('LM', code, [round(c * 1000, 1) for c in p])

# Starting values for calibrate_head.py: the generic head's own distances at these five guide points,
# so that step leaves the head unchanged. Real measurements are typed into the sidebar later.
def _mm(a, b, axis): return round(abs(pts[a][axis] - pts[b][axis]) * 1000, 3)
sc['measured_mm'] = {'cheekbone_width_mm': _mm('CHEEK_L', 'CHEEK_R', 0), 'temple_width_mm': _mm('TEMPLE_L', 'TEMPLE_R', 0),
                     'outer_eye_width_mm': _mm('EYE_L', 'EYE_R', 0), 'brow_to_chin_mm': _mm('BROW', 'CHIN', 2),
                     'nose_projection_mm': round(abs(pts['NOSE_TIP'].y - (pts['NOSE_CHEEK_L'].y + pts['NOSE_CHEEK_R'].y) / 2) * 1000, 3)}
sc['viewer_mode'] = 'SOLID'

# ---------- camera, text blocks, window ----------
cam = bpy.data.objects.new('VIEW_Camera', bpy.data.cameras.new('VIEW_Camera')); C_CTRL.objects.link(cam)
cam.location = (0.45, -0.75, 1.56); cam.rotation_euler = (math.pi / 2, 0, math.atan2(0.45, 0.75)); cam.data.lens = 85; cam.data.clip_start = 0.01
sc.camera = cam; cam.data.display_size = 0.02; cam.hide_viewport = True
for name, path in (('fit_viewer_panel.py', PANEL_PY), ('START HERE - face fit viewer', README)):
    t = bpy.data.texts.get(name) or bpy.data.texts.new(name); t.clear(); t.write(open(path, encoding='utf-8').read())
for wm in bpy.data.window_managers:
    for w in wm.windows: w.scene = sc
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
print('saved', OUT_BLEND)
print('=== END ===')
