"""Headless checks for the face-fit viewer file. Nothing is saved.

Usage (from the repository root):
  blender -b viewer/hand_mask_face_fit.blend --python-exit-code 1 --python tests/test_all.py -- viewer/fit_viewer_panel.py
Exit code 0 = every check passed, 1 = at least one failed. Takes about two minutes.
"""
import sys
import time
import json
import bpy
import bmesh
from mathutils import Vector

PANEL = sys.argv[sys.argv.index('--') + 1]
ns = {'__name__': 'panel'}
exec(compile(open(PANEL, encoding='utf-8').read(), PANEL, 'exec'), ns)

results = []
ctrl = bpy.data.objects['VIEW_FIT_CONTROL']
mobj = bpy.data.objects['VIEW_MEASUREMENTS']
HANDS = ('VIEW_Left_Hand', 'VIEW_Right_Hand')


def check(name, ok, detail=''):
    results.append((name, bool(ok)))
    print(('PASS  ' if ok else 'FAIL  ') + name + ('   [' + detail + ']' if detail else ''))


def setv(**kw):
    for k, v in kw.items():
        ctrl[k] = float(v)
    ctrl.update_tag()
    bpy.context.view_layer.update()


def stats(name):
    """(vertices, non-manifold edges, volume in cm3) of an object as currently displayed."""
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ev = bpy.data.objects[name].evaluated_get(dg)
    m = ev.to_mesh()
    bm = bmesh.new()
    bm.from_mesh(m)
    out = (len(bm.verts), sum(1 for e in bm.edges if not e.is_manifold), bm.calc_volume() * 1e6)
    bm.free()
    ev.to_mesh_clear()
    return out


def matches(model, typed, tol=0.05):
    return all(model.get(k) is not None and abs(model[k] - typed[k]) < tol for k in typed)


print('=== TESTS ===')
t_start = time.time()
saved = {k: float(ctrl[k]) for k in ('Wrap_mm', 'Nest_mm', 'Clearance_mm', 'Wrist_trim_mm', 'Cut_smooth_mm')}
orig = ns['typed_measurements']()

# 1 ---- file and panel
check('scene 06 is the active scene', bpy.context.scene.name == ns['SCENE'])
check('sidebar panel registers', hasattr(bpy.types, 'FV_PT_panel'))
check('ten measurements present', len(orig) == 10, str(len(orig)))
check('head matches the typed measurements', ns['in_sync']() and matches(ns['model_measurements'](), orig))
check('15 guide points present', len(ns['guide_objects']()) == 15)

# 2 ---- view modes and the face recess
setv(Wrist_trim_mm=0, Cut_smooth_mm=0, Clearance_mm=5)
for mode, _label in ns['MODES']:
    try:
        ns['set_mode'](mode)
        ok = bpy.context.scene.get('viewer_mode') == mode
    except Exception as exc:
        ok = False
        print('   ', exc)
    check('view mode ' + mode, ok)
ns['set_mode']('SOLID')
ns['set_bool'](False)
uncut = {h: stats(h) for h in HANDS}
check('hands are closed solids before any cut', all(uncut[h][1] == 0 for h in HANDS))
ns['set_mode']('CUT')
cut5 = {h: stats(h) for h in HANDS}
check('face recess leaves closed solids (gap 5 mm)', all(cut5[h][1] == 0 for h in HANDS))
check('face recess removes material', all(cut5[h][2] < uncut[h][2] - 0.5 for h in HANDS),
      ', '.join('%.1f -> %.1f cm3' % (uncut[h][2], cut5[h][2]) for h in HANDS))
setv(Clearance_mm=15)
cut15 = {h: stats(h) for h in HANDS}
check('larger padding gap removes more', all(cut15[h][2] < cut5[h][2] and cut15[h][1] == 0 for h in HANDS))
setv(Clearance_mm=5)
ns['set_mode']('SOLID')
ns['set_bool'](False)


def pair_box():
    """(depth in mm, front-most Y in mm) of the two hands together, as displayed."""
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    ys = []
    for h in HANDS:
        ev = bpy.data.objects[h].evaluated_get(dg)
        ys += [(ev.matrix_world @ Vector(c)).y * 1000 for c in ev.bound_box]
    return max(ys) - min(ys), min(ys)


setv(Wrap_mm=0)
d0 = pair_box()[0]
setv(Wrap_mm=45)
d45 = pair_box()[0]
check('Wrap slider bends the hands back', d45 > d0 + 10, 'pair depth %.1f -> %.1f mm' % (d0, d45))
setv(Wrap_mm=saved['Wrap_mm'], Nest_mm=0)
y0 = pair_box()[1]
setv(Nest_mm=20)
y20 = pair_box()[1]
check('Toward face slider moves the hands 1 mm per mm', abs((y20 - y0) - 20.0) < 0.5, 'moved %.1f mm for 20' % (y20 - y0))
setv(Nest_mm=saved['Nest_mm'])
ns['set_mode']('CUT')

# 3 ---- cut smoothing
plain_cutter = stats('VIEW_Face_Cutter')
setv(Cut_smooth_mm=6)
smooth_cutter = stats('VIEW_Face_Cutter')
smooth_cut = {h: stats(h) for h in HANDS}
check('cut smoothing refines the recess shape', smooth_cutter[0] > plain_cutter[0] * 2 and smooth_cutter[1] == 0,
      '%d -> %d vertices' % (plain_cutter[0], smooth_cutter[0]))
check('smoothed recess leaves closed solids', all(smooth_cut[h][1] == 0 for h in HANDS))
setv(Cut_smooth_mm=0)
ns['set_mode']('SOLID')
ns['set_bool'](False)

# 4 ---- wrist trim
full = float(ctrl['Wrist_full_mm'])
vols = []
ok_closed = True
for trim in (0.0, full * 0.5, full):
    setv(Wrist_trim_mm=trim)
    st = [stats(h) for h in HANDS]
    ok_closed = ok_closed and all(s[1] == 0 for s in st)
    vols.append(sum(s[2] for s in st))
check('trimmed hands are closed solids', ok_closed)
check('wrist trim removes more as it rises', vols[0] > vols[1] > vols[2], ' > '.join('%.1f' % v for v in vols) + ' cm3')
setv(Wrap_mm=0)
v0 = sum(stats(h)[2] for h in HANDS)
setv(Wrap_mm=45)
v45 = sum(stats(h)[2] for h in HANDS)
check('trim follows the wrist when Wrap changes', abs(v0 - v45) / v0 < 0.01, '%.1f vs %.1f cm3 at Wrap 0 / 45' % (v0, v45))
setv(Wrap_mm=saved['Wrap_mm'])
bpy.ops.faceviewer.wrist(full=False)
check('Full wrist button resets the trim', float(ctrl['Wrist_trim_mm']) == 0.0)
bpy.ops.faceviewer.wrist(full=True)
check('No wrist button sets the full trim', float(ctrl['Wrist_trim_mm']) == full)
setv(Wrist_trim_mm=0)

# 5 ---- changing measurements
change = {'Head_width_mm': orig['Head_width_mm'] + 6.0, 'Eye_socket_width_mm': orig['Eye_socket_width_mm'] + 4.0,
          'Nose_bridge_depth_mm': orig['Nose_bridge_depth_mm'] + 4.0, 'Socket_setback_mm': orig['Socket_setback_mm'] + 5.0,
          'Brow_to_nose_tip_mm': orig['Brow_to_nose_tip_mm'] + 6.0, 'Face_height_mm': orig['Face_height_mm'] + 8.0}
for k, v in change.items():
    mobj[k] = v
check('changed numbers are flagged before a resize', not ns['in_sync']())
res = bpy.ops.faceviewer.resize()
typed = ns['typed_measurements']()
check('Resize rebuilds the head to the new numbers', res == {'FINISHED'} and ns['in_sync']() and matches(ns['model_measurements'](), typed))
hm = stats('VIEW_Head_and_Neck')
check('resized head is a closed solid', hm[1] == 0)
mobj['Cheekbone_width_mm'] = 400.0
try:
    ns['resize_head'](bpy.context)
    rejected = False
except ValueError as exc:
    rejected = True
    print('    message:', exc)
check('an impossible number is rejected and nothing changes', rejected and matches(ns['model_measurements'](), typed))
bpy.ops.faceviewer.revert()
check('Put the numbers back restores the boxes', ns['in_sync']())
for k, v in orig.items():
    mobj[k] = v
ns['resize_head'](bpy.context)
check('original numbers restore the original head', ns['in_sync']() and matches(ns['model_measurements'](), orig))

# 6 ---- small controls
ns['set_mode']('SOLID')
ns['set_bool'](False)
guides = bpy.data.collections['VIEW_Landmarks']
before = guides.hide_viewport
bpy.ops.faceviewer.guides()
flipped = guides.hide_viewport != before
bpy.ops.faceviewer.guides()
check('Show / hide measurement points toggles', flipped and guides.hide_viewport == before)
named = ns['named_objects']()
before = named[0].show_name
bpy.ops.faceviewer.names()
flipped = all(o.show_name != before for o in named)
bpy.ops.faceviewer.names()
check('Show / hide point names toggles', flipped and named[0].show_name == before)
hand = bpy.data.objects['VIEW_Left_Hand']
before = hand.show_bounds
bpy.ops.faceviewer.bounds()
flipped = hand.show_bounds != before
bpy.ops.faceviewer.bounds()
check('Show / hide dimension boxes toggles', flipped and hand.show_bounds == before)
drag = bpy.data.objects['VIEW_THUMB_Left_DRAG']
home = drag.location.copy()
front0 = pair_box()[1]
drag.location = (home.x, home.y - 0.02, home.z)
bpy.context.view_layer.update()
front1 = pair_box()[1]
drag.location = home
bpy.context.view_layer.update()
check('thumb offset moves the thumb tip forward', front1 < front0 - 2, 'front of pair %.1f -> %.1f mm' % (front0, front1))

# 7 ---- print preparation (exports go to a temporary folder, never next to the model)
import os
import shutil
import struct
import tempfile
for k, v in saved.items():
    ctrl[k] = v
setv(Clearance_mm=saved['Clearance_mm'])
ns['set_mode']('SOLID')
ns['set_bool'](False)
mode_before, cut_before = bpy.context.scene.get('viewer_mode'), ns['bool_state']()
tmp_dir = tempfile.mkdtemp(prefix='handmask_test_')
ns['EXPORT_DIR'] = tmp_dir
try:
    res = bpy.ops.faceviewer.walls()
    chk = ns['stored_check']()
    check('Check for printing runs and stores a result', res == {'FINISHED'} and chk is not None)
    hands_ok = chk and all(chk['hands'][s]['open_edges'] == 0 and chk['hands'][s]['pieces_kept'] == 1 for s in ('Left', 'Right'))
    check('printed hands are watertight and in one piece', hands_ok,
          '; '.join('%s %d open, %d pieces' % (s, chk['hands'][s]['open_edges'], chk['hands'][s]['pieces_kept'])
                    for s in ('Left', 'Right')) if chk else 'no result')
    thin_ok = chk and all(a <= b <= c for a, b, c in (chk['hands'][s]['thin_cm2'] for s in ('Left', 'Right')))
    check('thin-wall areas grow with the limit', thin_ok,
          '; '.join('%s %s cm2' % (s, '/'.join('%.1f' % a for a in chk['hands'][s]['thin_cm2'])) for s in ('Left', 'Right')) if chk else '')
    check('check leaves the view as it was', bpy.context.scene.get('viewer_mode') == mode_before and ns['bool_state']() == cut_before)
    check('stored check matches current settings', chk and chk['signature'] == ns['print_signature']())
    setv(Nest_mm=saved['Nest_mm'] + 1)
    check('changing a slider marks the check out of date', chk and chk['signature'] != ns['print_signature']())
    setv(Nest_mm=saved['Nest_mm'])
    thin = bpy.data.objects.get(ns['THIN_OBJ'])
    if thin:
        was = thin.hide_viewport
        bpy.ops.faceviewer.thin()
        flipped = thin.hide_viewport != was
        bpy.ops.faceviewer.thin()
        check('thin-wall markers toggle', flipped and thin.hide_viewport == was)
    else:
        check('thin-wall markers toggle', True, 'no thin areas to mark')

    def read_stl(path):
        with open(path, 'rb') as fh:
            data = fh.read()
        n = struct.unpack('<I', data[80:84])[0]
        ok = len(data) == 84 + 50 * n
        zs, xs = [], []
        for i in range(0, n, max(1, n // 20000)):
            vals = struct.unpack('<12f', data[84 + 50 * i: 84 + 50 * i + 48])
            xs += vals[3::3]
            zs += vals[5::3]
        return ok, n, min(xs), max(xs), min(zs)

    res = bpy.ops.faceviewer.export()
    folder = bpy.context.scene.get('last_export', '')
    names = ('hand_left.stl', 'hand_right.stl', 'both_hands_reference.stl', 'report.txt')
    check('Export for printing writes the STL files and report', res == {'FINISHED'} and folder.startswith(tmp_dir)
          and all(os.path.isfile(os.path.join(folder, f)) for f in names))
    chk = ns['stored_check']()
    stl_ok, detail = True, []
    for side in ('Left', 'Right'):
        ok, n, x0, x1, z0 = read_stl(os.path.join(folder, 'hand_%s.stl' % side.lower()))
        f = chk['hands'][side]
        good = ok and n == f['triangles'] and abs((x1 - x0) - f['width_mm']) < 1.0 and abs(z0) < 0.5
        stl_ok = stl_ok and good
        detail.append('%s %d tris, %.1f mm wide' % (side, n, x1 - x0))
    check('STL files are complete, in millimetres, sitting on Z = 0', stl_ok, '; '.join(detail))
    report = open(os.path.join(folder, 'report.txt'), encoding='utf-8').read()
    check('report says watertight with no warnings', report.count('Watertight      yes') == 2 and 'Warnings\n  none' in report)

    res = bpy.ops.faceviewer.fittest()
    folder = bpy.context.scene.get('last_export', '')
    shell = os.path.join(folder, 'fit_test_shell.stl')
    ok, n, x0, x1, z0 = read_stl(shell) if os.path.isfile(shell) else (False, 0, 0, 0, 0)
    check('Export fit-test shell writes a complete STL', res == {'FINISHED'} and ok and n > 1000, '%d tris, %.1f mm wide' % (n, x1 - x0))
    import numpy as np
    shell_parts = []
    real_write_part = ns['write_part']
    ns['write_part'] = lambda folder, stem, co, tri: (shell_parts.append(co[np.unique(tri)]), real_write_part(folder, stem, co, tri))[1]
    _p, f_full = ns['export_fit_test'](bpy.context, contact_only=False)
    ns['write_part'] = real_write_part
    eye_z = ns['eye_line']()[0]
    near = [float(np.linalg.norm(shell_parts[0] - np.array([sx * 0.0313, -0.1078, eye_z]), axis=1).min()) * 1000 for sx in (1, -1)]
    check('the fit-test shell is open around both eyes: nothing inside or lining the eye sockets', min(near) > 20.0 and f_full['open_edges'] == 0,
          'nearest shell to the socket centres %.1f and %.1f mm (socket radius 16.5)' % tuple(near))
    _p, f_c0 = ns['export_fit_test'](bpy.context, contact_only=True, margin_mm=0)
    _p, f_c20 = ns['export_fit_test'](bpy.context, contact_only=True, margin_mm=20)
    check('contact-only fit-test shell is much smaller and still watertight',
          f_c0['open_edges'] == 0 and 0 < f_c0['volume_cm3'] < 0.6 * f_full['volume_cm3'],
          '%.1f of %.1f cm3, %d piece(s)' % (f_c0['volume_cm3'], f_full['volume_cm3'], f_c0['pieces_kept']))
    check('a larger margin keeps more of the fit-test shell',
          f_c0['volume_cm3'] < f_c20['volume_cm3'] <= f_full['volume_cm3'] + 0.01 and f_c20['open_edges'] == 0,
          'margin 20: %.1f cm3' % f_c20['volume_cm3'])
    fps = bpy.context.scene.fv_print
    fps.fit_contact, fps.fit_margin = True, 0.0
    res = bpy.ops.faceviewer.fittest()
    last = json.loads(bpy.context.scene.get('last_fit_test', '{}'))
    fps.fit_contact, fps.fit_margin = False, 8.0
    check('the sidebar tick box and margin drive the fit-test shell',
          res == {'FINISHED'} and last.get('contact_only') is True and abs(last.get('volume_cm3', 0) - f_c0['volume_cm3']) < 0.05,
          '%.1f cm3' % last.get('volume_cm3', 0))
    res = bpy.ops.faceviewer.cards()
    folder = bpy.context.scene.get('last_export', '')
    ok, n, x0, x1, z0 = read_stl(os.path.join(folder, 'profile_cards.stl')) if os.path.isfile(os.path.join(folder, 'profile_cards.stl')) else (False, 0, 0, 0, 0)
    card_world = []
    real_analyse = ns['analyse_solid']
    ns['analyse_solid'] = lambda co, tri: (card_world.append(co[np.unique(tri)]), real_analyse(co, tri))[1]
    _p, f_cards = ns['export_profile_cards'](bpy.context)
    ns['analyse_solid'] = real_analyse
    card_report = open(os.path.join(os.path.dirname(_p), 'report.txt'), encoding='utf-8').read()
    check('Export profile cards writes three flat, watertight cards that fit a 250 x 210 mm bed',
          res == {'FINISHED'} and ok and f_cards['pieces_kept'] == 3 and f_cards['open_edges'] == 0 and abs(f_cards['height_mm'] - 3.0) < 0.05
          and f_cards['width_mm'] <= 250 and f_cards['depth_mm'] <= 210 and all(v['pieces'] == 1 for v in f_cards['cards'].values())
          and 'Warnings        none' in card_report,
          'plate %.0f x %.0f x %.1f mm, %.1f cm3' % (f_cards['width_mm'], f_cards['depth_mm'], f_cards['height_mm'], f_cards['volume_cm3']))
    head_tree, _box = ns['_head_tree']()
    from mathutils import Vector as _V
    touch = [min((head_tree.find_nearest(_V(p))[3] for p in pts[::max(1, len(pts) // 4000)]), default=9) * 1000 for pts in card_world[:3]]
    h = f_cards['heights_mm']
    check('each card\'s inside edge lies on the face, at the stated height',
          len(touch) == 3 and max(touch) < 0.5 and abs(h['cheek'] + 24.0) < 0.01 and h['brow'] > 0 and h['centre'][1] > h['brow'],
          'nearest to the face %s mm; brow %+.1f, cheek %+.1f mm from the eye line' % (', '.join('%.2f' % t for t in touch), h['brow'], h['cheek']))
    cutters = [o.name for o in bpy.data.objects if o.name.startswith('VIEW_Face_Cutter.') or o.name.startswith('tmp_fit')]
    cutters += [o.name for o in bpy.data.objects if o.name.startswith('tmp_card')] + [m.name for m in bpy.data.meshes if m.name.startswith(('tmp_fit', 'tmp_card'))]
    check('fit-test and card exports leave no temporary objects', not cutters, ', '.join(cutters))
finally:
    shutil.rmtree(tmp_dir, ignore_errors=True)

# 8 ---- print options: join, strap slots, nostril gap, shell, collision (each builds the real parts)
ps = bpy.context.scene.fv_print
defaults = {k: getattr(ps, k) for k in ns['PRINT_OPTIONS']}
setv(Cut_smooth_mm=6, Wrist_trim_mm=full)
ns['set_mode']('SOLID')
ns['set_bool'](False)
plain = ns['check_walls'](bpy.context)
plain_cm3 = sum(f['volume_cm3'] for f in plain['hands'].values())
check('hand collision check reports no overlap on the default fit',
      plain['info']['overlap_cm3'] <= ns['OVERLAP_LIMIT_CM3'] and not plain['info']['overlap_trimmed'], '%.3f cm3' % plain['info']['overlap_cm3'])
check('nostril clearance is reported', plain['info'].get('nostril_clear_mm', 0) > 0, '%.1f mm' % plain['info'].get('nostril_clear_mm', 0))

ps.strap = True
helpers_ok = all(bpy.data.objects.get('VIEW_Print_slot_' + s) is not None and not bpy.data.objects['VIEW_Print_slot_' + s].hide_viewport for s in ('Left', 'Right'))
check('strap option shows its orange preview shapes', helpers_ok)
slotted = ns['check_walls'](bpy.context)
slot_cm3 = plain_cm3 - sum(f['volume_cm3'] for f in slotted['hands'].values())
check('strap slots cut a 1 inch slot through each hand and leave them sound',
      all(f['open_edges'] == 0 and f['pieces_kept'] == 1 for f in slotted['hands'].values())
      and all(1.5 < plain['hands'][s]['volume_cm3'] - slotted['hands'][s]['volume_cm3'] < 6.0 for s in ('Left', 'Right')),
      '%.1f cm3 removed in total' % slot_cm3)
check('a print option marks the earlier check out of date', plain['signature'] != ns['print_signature']())

ps.strap_depth = 8.0
pocket = ns['check_walls'](bpy.context)
pocket_cm3 = {s: slotted['hands'][s]['volume_cm3'] - pocket['hands'][s]['volume_cm3'] for s in ('Left', 'Right')}
check('an 8 mm slot depth cuts a blind pocket from the back, about 27 x 4 x 8 mm, and the hands stay sound',
      all(f['open_edges'] == 0 and f['pieces_kept'] == 1 for f in pocket['hands'].values())
      and all(0.4 < plain['hands'][s]['volume_cm3'] - pocket['hands'][s]['volume_cm3'] < 1.1 for s in ('Left', 'Right')),
      ', '.join('%s %.2f cm3' % (s, plain['hands'][s]['volume_cm3'] - pocket['hands'][s]['volume_cm3']) for s in ('Left', 'Right')))
ps.strap_style = 'CORD'
ps.cord_hole = 1.5
ps.strap_depth = 0.0
cord_ok = all(not bpy.data.objects['VIEW_Print_cord_' + s].hide_viewport and bpy.data.objects['VIEW_Print_slot_' + s].hide_viewport for s in ('Left', 'Right'))
check('cord pin holes replace the slot preview', cord_ok)
corded = ns['check_walls'](bpy.context)
check('1.5 mm cord pin holes go right through each hand and leave them sound',
      all(f['open_edges'] == 0 and f['pieces_kept'] == 1 for f in corded['hands'].values())
      and all(0.01 < plain['hands'][s]['volume_cm3'] - corded['hands'][s]['volume_cm3'] < 0.3 for s in ('Left', 'Right')),
      ', '.join('%s %.3f cm3' % (s, plain['hands'][s]['volume_cm3'] - corded['hands'][s]['volume_cm3']) for s in ('Left', 'Right')))
before = bpy.data.objects['VIEW_Print_cord_Left'].matrix_world.translation.copy()
ps.strap_inset = 30.0
moved_in = bpy.data.objects['VIEW_Print_cord_Left'].matrix_world.translation.copy()
ps.strap_height = 20.0
moved_up = bpy.data.objects['VIEW_Print_cord_Left'].matrix_world.translation.copy()
check('the strap position sliders move the cut in X and Z',
      abs((before.x - moved_in.x) * 1000 - 18.0) < 0.5 and abs((moved_up.z - moved_in.z) * 1000 - 20.0) < 0.5,
      'moved %.1f mm in, %.1f mm up' % ((before.x - moved_in.x) * 1000, (moved_up.z - moved_in.z) * 1000))
for k in ('strap_style', 'cord_hole', 'strap_depth', 'strap_inset', 'strap_height'):
    setattr(ps, k, defaults[k])

ps.join = True
joined = ns['check_walls'](bpy.context)
mask = joined['hands'].get('Mask')
check('join makes one watertight part with no added material',
      mask is not None and len(joined['hands']) == 1 and mask['open_edges'] == 0 and mask['pieces_kept'] == 1
      and mask['volume_cm3'] <= sum(f['volume_cm3'] for f in slotted['hands'].values()) + 0.5,
      'mask %.1f cm3 against %.1f cm3 for the two hands; lean %.1f mm' % (mask['volume_cm3'] if mask else 0, plain_cm3 - slot_cm3, joined['info'].get('lean_mm', 0)))
check('join leans the fingertips by half the gap plus the overlap',
      abs(joined['info'].get('lean_mm', 0) - (joined['info'].get('finger_gap_mm', 0) / 2 + ps.join_overlap)) < 0.01 and joined['info'].get('lean_mm', 9) < 5,
      'gap %.2f mm, overlap %.1f mm' % (joined['info'].get('finger_gap_mm', 0), ps.join_overlap))
ns['set_mode']('PRINT')
shown = [o.name for o in bpy.data.objects if o.name.startswith(ns['RESULT_PREFIX']) and not o.hide_viewport]
check('Show print result displays the joined mask and hides the hands', shown == [ns['RESULT_PREFIX'] + '_Mask'] and all(o.hide_viewport for o in ns['hands']()), ', '.join(shown))
ns['set_mode']('SOLID')
check('leaving the print result hides it again', all(o.hide_viewport for o in bpy.data.objects if o.name.startswith(ns['RESULT_PREFIX'])) and not any(o.hide_viewport for o in ns['hands']()))

ps.nostril_gap = 25.0
vented = ns['check_walls'](bpy.context)
check('nostril gap clears space around the nostrils', vented['info'].get('nostril_clear_mm', 0) >= min(24.0, joined['info'].get('nostril_clear_mm', 0) + 0.5)
      and vented['hands']['Mask']['open_edges'] == 0 and vented['hands']['Mask']['pieces_kept'] == 1,
      '%.1f mm clear before, %.1f mm after' % (joined['info'].get('nostril_clear_mm', 0), vented['info'].get('nostril_clear_mm', 0)))
ps.nostril_gap = 0.0

ps.join = False
ps.shell = True
folder_before = bpy.context.scene.get('last_export', '')
tmp_dir = tempfile.mkdtemp(prefix='handmask_test_')
ns['EXPORT_DIR'] = tmp_dir
try:
    folder, shelled, warns = ns['export_for_printing'](bpy.context)
    names = sorted(os.listdir(folder))
    check('hollow shell export writes shelled files', names == ['both_hands_reference.stl', 'hand_left_shelled.stl', 'hand_right_shelled.stl', 'report.txt'], ', '.join(names))
    ok = all(f['open_edges'] == 0 and f['pieces_kept'] == 1 and f['cavities'] >= 1 and f['volume_cm3'] < 0.5 * f['solid_cm3'] for f in shelled['hands'].values())
    check('shelled hands are watertight, hollow and much lighter', ok and not warns,
          '; '.join('%s %.0f of %.0f cm3, %d hollow' % (s, f['volume_cm3'], f['solid_cm3'], f['cavities']) for s, f in shelled['hands'].items()))
    wall_ok = all(f['thin_cm2'][2] < 0.08 * f['area_cm2'] for f in shelled['hands'].values())
    check('shell walls are not thinner than asked over most of the part', wall_ok,
          '; '.join('%s %.1f%% under 2.0 mm' % (s, 100 * f['thin_cm2'][2] / f['area_cm2']) for s, f in shelled['hands'].items()))
finally:
    shutil.rmtree(tmp_dir, ignore_errors=True)
for k, v in defaults.items():
    setattr(ps, k, v)
check('print options restored; previews hidden', all(o.hide_viewport for o in bpy.data.collections[ns['HELPERS']].objects))
left_over = [o.name for o in bpy.data.objects if o.name.startswith('tmp')] + [v.name for v in bpy.data.volumes if v.name.startswith('tmp')]
check('print options leave no temporary data', not left_over, ', '.join(left_over))
setv(Cut_smooth_mm=0, Wrist_trim_mm=0)

# 9 ---- replacing the hands with the user's own model
import struct
import numpy as np
SAMPLE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'samples', 'sample_mask_blank.stl')
ms = bpy.context.scene.fv_model
tmp_dir = tempfile.mkdtemp(prefix='handmask_test_')
ns['EXPORT_DIR'] = tmp_dir


def sample_variant(name, scale):
    data = open(SAMPLE, 'rb').read()
    n = struct.unpack('<I', data[80:84])[0]
    arr = np.frombuffer(data, dtype=np.dtype([('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')]), count=n, offset=84).copy()
    arr['v'] *= scale
    path = os.path.join(tmp_dir, name)
    with open(path, 'wb') as fh:
        fh.write(b' ' * 80)
        fh.write(struct.pack('<I', n))
        fh.write(arr.tobytes())
    return path


def model_gap_mm(ob):
    bpy.context.view_layer.update()
    tree, _box = ns['_head_tree']()
    m = np.array(ob.matrix_world)
    pts = ns['_model_samples'](ob) @ m[:3, :3].T + m[:3, 3]
    return min(tree.find_nearest(q)[3] for q in pts.tolist()) * 1000.0


try:
    ns['set_mode']('SOLID')
    ns['set_bool'](False)
    res = bpy.ops.faceviewer.replace(filepath=SAMPLE)
    own = ns['custom_model']()
    ext = [v * 1000 for v in ns['model_extent'](own)] if own else [0, 0, 0]
    check('Replace with new model loads a file in place of the hands',
          res == {'FINISHED'} and own is not None and all(h.hide_viewport for h in ns['hands']()) and not own.hide_viewport
          and own['units'] == 'millimetres' and abs(ext[0] - 190) < 0.5 and abs(ext[2] - 150) < 0.5 and abs(ext[1] - 60) < 0.5,
          'read as %s, %.0f x %.0f x %.0f mm' % (own['units'] if own else '?', ext[0], ext[2], ext[1]))
    cx, cz = ns['face_centre']()
    check('the model\'s centre of mass sits on the middle of the face', abs(own.location.x - cx) < 1e-5 and abs(own.location.z - cz) < 1e-5,
          'x %.1f mm, %.1f mm above the eye line' % (own.location.x * 1000, (own.location.z - 1.5525) * 1000))
    y10 = own.location.y
    ms.toward = 0.0
    gap0 = model_gap_mm(own)
    check('at Toward face 0 the model just touches the face; 10 pushes it 10 mm in', gap0 < 0.5 and abs((y10 - own.location.y) * 1000 - 10.0) < 0.01,
          'gap %.2f mm, moved %.2f mm' % (gap0, (y10 - own.location.y) * 1000))
    ms.height, ms.tilt, ms.side = 20.0, 15.0, 12.0
    gap1 = model_gap_mm(own)
    check('the model stays seated on the face when moved and tilted', gap1 < 0.5 and abs(own.location.z - cz - 0.020) < 1e-5 and abs(own.location.x - 0.012) < 1e-5,
          'gap %.2f mm' % gap1)
    bpy.ops.faceviewer.modelfit(action='CENTRE')
    ms.tilt = 0.0
    bpy.ops.faceviewer.modelturn(axis='roll')
    ext = [v * 1000 for v in ns['model_extent'](own)]
    check('a quarter turn swaps width and height; Centre puts the model back', abs(ext[0] - 150) < 0.5 and abs(ext[2] - 190) < 0.5 and abs(own.location.x) < 1e-5,
          '%.0f wide x %.0f high' % (ext[0], ext[2]))
    bpy.ops.faceviewer.modelfit(action='SIZE')
    want = ns['FACE_COVER'] * ns['model_measurements']()['Head_width_mm']
    got = ns['model_extent'](own)[0] * 1000
    check('Size to face makes the model 1.3 head widths wide', abs(got - want) < 0.5, '%.1f mm, wanted %.1f' % (got, want))
    ms.roll = 0.0
    ms.size = 190.0
    ms.toward = 10.0

    setv(Cut_smooth_mm=0)
    before_cm3 = ns['analyse_solid'](*ns['world_arrays'](own, bpy.context.evaluated_depsgraph_get()))[1]['volume_cm3']
    ps.strap = True
    plain = ns['check_walls'](bpy.context)
    f = plain['hands'].get('Model', {})
    check('Check for printing builds the model with the recess and two strap slots',
          list(plain['hands']) == ['Model'] and f['open_edges'] == 0 and f['pieces_kept'] == 1 and f['volume_cm3'] < before_cm3 - 3.0
          and plain['info'].get('custom') and plain['signature'] == ns['print_signature'](),
          '%.1f of %.1f cm3' % (f.get('volume_cm3', 0), before_cm3))
    ms.height = 5.0
    check('moving the model marks the print check out of date', ns['stored_check']()['signature'] != ns['print_signature']())
    ms.height = 0.0
    folder, result, warns = ns['export_for_printing'](bpy.context)
    names = sorted(os.listdir(folder))
    report = open(os.path.join(folder, 'report.txt'), encoding='utf-8').read()
    check('export writes the model as one STL with its placement in the report',
          names == ['mask_custom.stl', 'report.txt'] and 'sample_mask_blank.stl' in report and 'Your model' in report, ', '.join(names))
    ps.strap = False
    _p, ft = ns['export_fit_test'](bpy.context, contact_only=True, margin_mm=8)
    check('the fit-test shell follows the model', ft['open_edges'] == 0 and 0 < ft['volume_cm3'] < 40, '%.1f cm3' % ft['volume_cm3'])

    r_m = ns['replace_model'](bpy.context, sample_variant('in_metres.stl', 0.001))
    r_big = ns['replace_model'](bpy.context, sample_variant('too_big.stl', 10.0))
    check('units are worked out from the size; a model of the wrong size is fitted to the face',
          r_m['units'] == 'metres' and abs(r_m['width_mm'] - 190) < 0.5 and not r_m['resized']
          and r_big['resized'] and abs(r_big['width_mm'] - want) < 0.5,
          'metres file %.0f mm wide; 1.9 m file resized to %.0f mm wide' % (r_m['width_mm'], r_big['width_mm']))
    try:
        bpy.ops.faceviewer.replace(filepath=PANEL)
        refused = ''
    except RuntimeError as exc:           # an operator that reports an error raises this when called from a script
        refused = str(exc)
    check('an unsupported file is refused with a message and the model is kept', 'not supported' in refused and ns['custom_model']() is not None)

    res = bpy.ops.faceviewer.hands()
    left_over = [o.name for o in bpy.data.objects if 'Custom' in o.name or o.name.startswith('tmp')] + [m.name for m in bpy.data.meshes if 'Custom' in m.name]
    check('Back to the hands removes the model and shows the hands again',
          res == {'FINISHED'} and ns['custom_model']() is None and not any(h.hide_viewport for h in ns['hands']()) and not left_over, ', '.join(left_over))
    again = ns['check_walls'](bpy.context)
    check('the hands check as before once they are back', sorted(again['hands']) == ['Left', 'Right']
          and all(f['open_edges'] == 0 and f['pieces_kept'] == 1 for f in again['hands'].values()) and not again['info'].get('custom'))
finally:
    if ns['custom_model']() is not None:
        ns['restore_hands'](bpy.context)
    shutil.rmtree(tmp_dir, ignore_errors=True)

# 10 ---- eye openings and sight, top strap, padding pockets, bridge, drain holes, bed, weight, formats, saved fits
import zipfile
import math
from mathutils import Euler
ui = bpy.context.scene.fv_ui
tmp_dir = tempfile.mkdtemp(prefix='handmask_test_')
ns['EXPORT_DIR'] = tmp_dir
try:
    bpy.ops.faceviewer.preset(action='RESET')
    ns['set_mode']('SOLID')
    ns['set_bool'](False)
    check('the sidebar sections are registered', all(hasattr(bpy.types, c.__name__) for c in ns['PANELS']) and len(ns['PANELS']) == 10)
    base = ns['check_walls'](bpy.context)
    bi = base['info']
    base_cm3 = sum(f['volume_cm3'] for f in base['hands'].values())
    check('the print check reports what each eye can see', set(bi['sight']) == {'Left', 'Right'} and all(0 <= s['clear_pct'] <= 100 for s in bi['sight'].values()),
          ', '.join('%s %.0f%%, ahead %s' % (k, s['clear_pct'], 'clear' if s['ahead'] else 'blocked') for k, s in bi['sight'].items()))
    check('the print check estimates weight and finds the centre of mass', 40 < bi['mass_g'] < base_cm3 * 1.24 and len(bi.get('com_mm', [])) == 3,
          '%.0f g at %.0f%% infill, against %.0f g solid' % (bi['mass_g'], bi['infill'], base_cm3 * 1.24))
    check('each hand fits the Prusa MK4 bed', bi['bed'][1:] == [250.0, 210.0, 210.0] and all(f['bed_fit'] == 'fits' for f in base['hands'].values()))
    fit = ns['bed_fit']
    check('the bed check tells fits, fits if turned and too big apart',
          fit((150, 57, 140), (250, 210, 210)) == 'fits' and fit((150, 57, 230), (250, 210, 210)) == 'turn' and fit((264, 57, 150), (250, 210, 210)) == 'big')

    ps.eye, ps.eye_width, ps.eye_height = True, 70.0, 20.0
    eyes = ns['check_walls'](bpy.context)
    eyes_cm3 = sum(f['volume_cm3'] for f in eyes['hands'].values())
    seen = lambda r: sum(s['clear_pct'] for s in r['info']['sight'].values())
    check('eye openings remove material, widen the view and leave closed solids',
          eyes_cm3 < base_cm3 - 1.0 and seen(eyes) >= seen(base) and all(f['open_edges'] == 0 and f['pieces_kept'] == 1 for f in eyes['hands'].values()),
          '%.1f to %.1f cm3; view %.0f%% to %.0f%%' % (base_cm3, eyes_cm3, seen(base) / 2, seen(eyes) / 2))
    ps.eye = False
    ps.strap_top = True
    ps.pads = True
    tops = ns['check_walls'](bpy.context)
    tops_cm3 = sum(f['volume_cm3'] for f in tops['hands'].values())
    check('top strap slots and padding pockets are cut and the hands stay sound',
          tops['info'].get('top_slots') == 2 and tops_cm3 < base_cm3 - 1.0 and all(f['open_edges'] == 0 for f in tops['hands'].values()),
          '%.1f to %.1f cm3' % (base_cm3, tops_cm3))
    ps.strap_top = False
    pads_only = ns['check_walls'](bpy.context)
    pads_cm3 = sum(f['volume_cm3'] for f in pads_only['hands'].values())
    check('padding pockets alone remove material from the recess', tops_cm3 < pads_cm3 < base_cm3 - 0.05, '%.2f cm3 removed' % (base_cm3 - pads_cm3))
    ps.pads = False

    ps.join = True
    j0 = ns['check_walls'](bpy.context)
    ps.brace, ps.brace_size = True, 16.0
    j1 = ns['check_walls'](bpy.context)
    check('the bridge adds material behind the join and the mask stays one watertight piece',
          j1['info'].get('brace') and j1['hands']['Mask']['pieces_kept'] == 1 and j1['hands']['Mask']['open_edges'] == 0
          and j1['hands']['Mask']['volume_cm3'] > j0['hands']['Mask']['volume_cm3'] + 0.3,
          '%.1f to %.1f cm3' % (j0['hands']['Mask']['volume_cm3'], j1['hands']['Mask']['volume_cm3']))
    check('the joined mask is flagged as too big for the bed', j1['hands']['Mask']['bed_fit'] == 'big', '%.0f mm wide' % j1['hands']['Mask']['width_mm'])
    ps.join = ps.brace = False

    ps.shell, ps.drain = True, True
    dr = ns['check_walls'](bpy.context)
    check('drain holes open every hollow to the outside and the parts stay watertight',
          dr['info'].get('drain_holes') == 4 and all(f['cavities'] == 0 and f['open_edges'] == 0 and f['pieces_kept'] == 1 for f in dr['hands'].values()))
    ps.shell = ps.drain = False

    ps.file_format, ps.orient = 'BOTH', 'BACK_DOWN'
    folder, result, warns = ns['export_for_printing'](bpy.context)
    names = sorted(os.listdir(folder))
    model = zipfile.ZipFile(os.path.join(folder, 'hand_left.3mf')).read('3D/3dmodel.model').decode('utf-8')
    data = open(os.path.join(folder, 'hand_left.stl'), 'rb').read()
    zs = [struct.unpack('<f', data[84 + 50 * i + 12 + 8 + 12 * k: 84 + 50 * i + 12 + 12 + 12 * k])[0] for i in range(0, struct.unpack('<I', data[80:84])[0], 50) for k in range(3)]
    fl = result['hands']['Left']
    check('export writes STL and 3MF files, lying down, in millimetres',
          names == ['both_hands_reference.stl', 'hand_left.3mf', 'hand_left.stl', 'hand_right.3mf', 'hand_right.stl', 'report.txt']
          and 'unit="millimeter"' in model and model.count('<triangle ') == fl['triangles'] and abs(max(zs) - fl['depth_mm']) < 2.0,
          'STL is %.0f mm tall lying down; the hand is %.0f mm deep' % (max(zs), fl['depth_mm']))
    ps.file_format, ps.orient = 'STL', 'AS_POSED'

    ui.preset_name = 'test fit'
    setv(Wrap_mm=22)
    ps.eye_width = 44.0
    bpy.ops.faceviewer.preset(action='SAVE')
    setv(Wrap_mm=35)
    ps.eye_width = 80.0
    ps.strap = True
    ui.preset_pick = 'test fit'
    bpy.ops.faceviewer.preset(action='LOAD')
    loaded = abs(ctrl['Wrap_mm'] - 22) < 1e-6 and abs(ps.eye_width - 44) < 1e-6 and not ps.strap
    bpy.ops.faceviewer.preset(action='RESET')
    reset = abs(ctrl['Wrap_mm'] - 15) < 1e-6 and abs(ps.eye_width - 30) < 1e-6
    bpy.ops.faceviewer.preset(action='DELETE')
    check('a saved fit comes back when loaded; Reset restores the starting sliders; Delete removes it', loaded and reset and not ns['presets']())
    page = open(ns['export_summary'](bpy.context), encoding='utf-8').read()
    check('the fit summary page lists the measurements and options', 'fit summary' in page and '1 Cheekbones' in page and 'Eye openings' in page and 'Wrap' in page)

    r_in = ns['replace_model'](bpy.context, sample_variant('in_inches.stl', 1 / 25.4))
    ms.units = 'IN'
    w_in = ns['model_extent'](ns['custom_model']())[0] * 1000
    check('choosing Inches gives a model in inches its true size', r_in['units'] == 'centimetres' and abs(w_in - 190) < 0.5, 'read as %s, then %.0f mm wide' % (r_in['units'], w_in))
    ns['restore_hands'](bpy.context)
finally:
    if ns['custom_model']() is not None:
        ns['restore_hands'](bpy.context)
    bpy.ops.faceviewer.preset(action='RESET')
    shutil.rmtree(tmp_dir, ignore_errors=True)

# 11 ---- a face scan in place of the measured head
tmp_dir = tempfile.mkdtemp(prefix='handmask_test_')
try:
    gen = bpy.data.meshes[ns['GENERIC']]
    gco = np.empty(len(gen.vertices) * 3)
    gen.vertices.foreach_get('co', gco)
    gco = gco.reshape(-1, 3)
    gen.calc_loop_triangles()
    gtri = np.empty(len(gen.loop_triangles) * 3, dtype=np.int32)
    gen.loop_triangles.foreach_get('vertices', gtri)
    gtri = gtri.reshape(-1, 3)
    gtri = gtri[(gco[gtri][:, :, 1] < -0.03).all(1) & (gco[gtri][:, :, 2] > 1.42).all(1)]     # the front of the head only, like a phone scan
    tip = np.array(ns['nose_guide']())
    rot = np.array(Euler((math.radians(8.0), 0, 0)).to_matrix())
    moved = ((gco - tip) * 1.06) @ rot.T + np.array([0.31, -0.22, 0.4])                       # 6% bigger, nodded 8 degrees, somewhere else
    rec = np.zeros(len(gtri), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    rec['v'] = (moved[gtri] * 1000.0).astype('<f4')
    scan_path = os.path.join(tmp_dir, 'stand_in_scan.stl')
    with open(scan_path, 'wb') as fh:
        fh.write(b' ' * 80)
        fh.write(np.uint32(len(gtri)).tobytes())
        fh.write(rec.tobytes())
    expected = ((gco - tip) * 1.06) + tip
    expected = expected[(expected[:, 1] < -0.09) & (expected[:, 2] > 1.46) & (expected[:, 2] < 1.62)]
    head = bpy.data.objects['VIEW_Head_and_Neck']
    n_measured = len(head.data.vertices)

    res = bpy.ops.faceviewer.scan(filepath=scan_path)
    scan = bpy.data.objects.get(ns['SCAN'])
    check('Load a face scan reads the file and puts its nose tip on the model\'s nose tip',
          res == {'FINISHED'} and scan is not None and scan['units'] == 'millimetres' and (scan.location - ns['nose_guide']()).length < 1e-5
          and len(head.data.vertices) == n_measured, 'read as %s' % (scan['units'] if scan else '?'))
    bpy.context.scene.fv_scan.tilt = -8.0
    res = bpy.ops.faceviewer.scanuse(action='USE')
    tree, _box = ns['_head_tree']()
    err = np.array([tree.find_nearest(q)[3] for q in expected.tolist()]) * 1000.0
    check('Use this scan as the head replaces the head with the scanned surface',
          res == {'FINISHED'} and head.get('scan_file') == 'stand_in_scan.stl' and bpy.data.objects.get(ns['SCAN']) is None
          and len(head.data.vertices) != n_measured and err.mean() < 1.5 and err.max() < 3.0,
          'mean %.2f mm, worst %.2f mm from the surface that was scanned' % (err.mean(), err.max()))
    ns['set_bool'](True)
    on_scan = ns['check_walls'](bpy.context)
    check('the recess and print check work on the scanned head',
          all(f['open_edges'] == 0 and f['pieces_kept'] == 1 for f in on_scan['hands'].values()) and 'scan' in on_scan['signature']
          and len(bpy.data.objects['VIEW_Face_Cutter'].data.vertices) > 20000)
    ns['set_bool'](False)
    try:
        bpy.ops.faceviewer.resize()
        refused = False
    except RuntimeError:
        refused = True
    check('the measurement resize is refused while a scan is the head', refused and head.get('scan_file'))
    res = bpy.ops.faceviewer.scanuse(action='BACK')
    left_over = [m.name for m in bpy.data.meshes if 'scan' in m.name.lower() or 'measured' in m.name.lower()] + [o.name for o in bpy.data.objects if o.name.startswith('tmp')]
    check('Back to measured head restores the head exactly and leaves nothing behind',
          res == {'FINISHED'} and len(head.data.vertices) == n_measured and not head.get('scan_file') and ns['in_sync']() and not left_over, ', '.join(left_over))
    bpy.ops.faceviewer.scan(filepath=scan_path)
    bpy.ops.faceviewer.scanuse(action='CANCEL')
    check('Cancel discards a scan that was only being lined up', bpy.data.objects.get(ns['SCAN']) is None and len(head.data.vertices) == n_measured)
finally:
    if bpy.data.objects.get(ns['SCAN']) or bpy.data.objects['VIEW_Head_and_Neck'].get('scan_file'):
        ns['remove_scan'](bpy.context)
    ns['set_mode']('SOLID')
    shutil.rmtree(tmp_dir, ignore_errors=True)

for k, v in saved.items():
    ctrl[k] = v
failed =[n for n, ok in results if not ok]
print('=== %d passed, %d failed, %.0f s ===' % (len(results) - len(failed), len(failed), time.time() - t_start))
if failed:
    raise SystemExit(1)
