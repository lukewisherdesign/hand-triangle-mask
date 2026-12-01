"""Resizes VIEW_Head_and_Neck (scene 06) so the guide-point distances equal the wearer's measurements.
Edits the given .blend in place. Refuses to run twice.
Usage: blender -b <viewer.blend> --python calibrate_head.py -- <panel.py> <readme.md>

Warp (original coordinates, metres):
  z' = z_eye  + sz * (z - z_eye)          sz from brow-to-chin
  y' = y_nose + sy * (y - y_nose)         sy from nose projection
  x' = x * s(|x|, z)                      s = smooth field through the three width ratios
Fixed point: nose tip (front-back), eye line (height), centre line (left-right).
"""
import bpy, bmesh, sys, json
import numpy as np
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
PANEL_PY, README = args[0], args[1]
SIGMA = 0.015
VOXEL = 0.002
print('=== CALIBRATE ===')
sc = bpy.data.scenes['06 - Face fit viewer']
assert bpy.context.scene == sc, 'file must open on scene 06'
head = bpy.data.objects['VIEW_Head_and_Neck']
cutter = bpy.data.objects['VIEW_Face_Cutter']
assert not head.get('calibrated'), 'head is already resized'
target = dict(sc['measured_mm'])
lm_obj = {o['landmark']: o for o in bpy.data.collections['VIEW_Landmarks'].objects if 'landmark' in o}
lm = {k: o.location.copy() for k, o in lm_obj.items()}
assert len(lm) == 11, lm.keys()

def measures(p):
    plane_y = (p['NOSE_CHEEK_L'].y + p['NOSE_CHEEK_R'].y) / 2
    return {'cheekbone_width_mm': abs(p['CHEEK_L'].x - p['CHEEK_R'].x) * 1000, 'temple_width_mm': abs(p['TEMPLE_L'].x - p['TEMPLE_R'].x) * 1000,
            'outer_eye_width_mm': abs(p['EYE_L'].x - p['EYE_R'].x) * 1000, 'brow_to_chin_mm': abs(p['BROW'].z - p['CHIN'].z) * 1000,
            'nose_projection_mm': abs(p['NOSE_TIP'].y - plane_y) * 1000}
before = measures(lm)
ratio = {k: target[k] / before[k] for k in before}
print('before', {k: round(v, 1) for k, v in before.items()})
print('ratios', {k: round(v, 3) for k, v in ratio.items()})
assert all(0.7 < r < 1.6 for r in ratio.values()), 'implausible ratio; check guide points'

sz, sy = ratio['brow_to_chin_mm'], ratio['nose_projection_mm']
z0 = (lm['EYE_L'].z + lm['EYE_R'].z) / 2
y0 = lm['NOSE_TIP'].y
pairs = [('CHEEK', 'cheekbone_width_mm'), ('TEMPLE', 'temple_width_mm'), ('EYE', 'outer_eye_width_mm')]
centres = np.array([[(abs(lm[c + '_L'].x) + abs(lm[c + '_R'].x)) / 2, (lm[c + '_L'].z + lm[c + '_R'].z) / 2] for c, _ in pairs])
want = np.array([ratio[k] for _, k in pairs])
s0 = float(want.mean())
def kern(a, b):
    d2 = ((a[:, None, :] - b[None, :, :]) ** 2).sum(-1)
    return np.exp(-d2 / (2 * SIGMA ** 2))
weights = np.linalg.solve(kern(centres, centres), want - s0)
def warp_array(co):
    co = np.asarray(co, dtype=float).reshape(-1, 3)
    s = s0 + kern(np.stack([np.abs(co[:, 0]), co[:, 2]], axis=1), centres) @ weights
    out = co.copy()
    out[:, 0] = co[:, 0] * s
    out[:, 1] = y0 + sy * (co[:, 1] - y0)
    out[:, 2] = z0 + sz * (co[:, 2] - z0)
    return out, s

# ---- head: keep the generic shape in the file, warp a copy ----
me = head.data
generic = me.copy(); generic.name = 'VIEW_Head_and_Neck_GENERIC_mesh'; generic.use_fake_user = True
n = len(me.vertices)
co = np.empty(n * 3); me.vertices.foreach_get('co', co)
new, s = warp_array(co)
print('x-scale field over head: min %.3f max %.3f base %.3f' % (s.min(), s.max(), s0))
me.vertices.foreach_set('co', new.ravel()); me.update()
bm = bmesh.new(); bm.from_mesh(me)
assert all(e.is_manifold for e in bm.edges), 'head no longer closed'
vol = bm.calc_volume(); bm.free()
lo, hi = new.min(0), new.max(0)
old = co.reshape(-1, 3)
print('generic head box mm', np.round((old.max(0) - old.min(0)) * 1000, 0), '-> resized', np.round((hi - lo) * 1000, 0), 'volume L %.2f' % (vol * 1000))

# ---- guide points ride along with the surface ----
after_pts = {}
for k, o in lm_obj.items():
    p, _ = warp_array([tuple(lm[k])]); o.location = Vector(p[0]); after_pts[k] = o.location.copy()
after = measures(after_pts)
print('after ', {k: round(v, 2) for k, v in after.items()})
print('target', target)
assert all(abs(after[k] - target[k]) < 0.05 for k in target), 'did not reach the measurements'

# ---- new cutter from the resized head ----
tmp = bpy.data.objects.new('tmp_cut', me.copy()); sc.collection.objects.link(tmp)
rm = tmp.modifiers.new('vox', 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = VOXEL; rm.use_smooth_shade = True
dg = bpy.context.evaluated_depsgraph_get(); dg.update()
cut_me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
tmpdata = tmp.data; bpy.data.objects.remove(tmp); bpy.data.meshes.remove(tmpdata)
assert len(cut_me.vertices) > 20000, 'voxel remesh did not run'
old_cut = cutter.data; cutter.data = cut_me; bpy.data.meshes.remove(old_cut); cut_me.name = 'VIEW_Face_Cutter_mesh'
print('cutter verts', len(cut_me.vertices), 'modifiers', [m.name for m in cutter.modifiers])

head['calibrated'] = 1
head['calibration_status'] = 'Resized so the 11 guide points match the wearer\'s five measurements. Fixed point: nose tip, eye line, centre line.'
head['calibration_json'] = json.dumps({'measured_mm': target, 'generic_mm': before, 'scale_height': sz, 'scale_depth': sy,
                                       'scale_width_at': {c: float(w) for (c, _), w in zip(pairs, want)}, 'width_base': s0, 'sigma_m': SIGMA})
sc['generic_mm'] = {k: float(v) for k, v in before.items()}
for name, path in (('fit_viewer_panel.py', PANEL_PY), ('START HERE - face fit viewer', README)):
    t = bpy.data.texts.get(name) or bpy.data.texts.new(name); t.clear(); t.write(open(path, encoding='utf-8').read())
bpy.ops.wm.save_mainfile()
print('=== END ===')
