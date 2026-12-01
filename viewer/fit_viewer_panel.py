"""Hand mask face-fit viewer: sidebar for scene '06 - Face fit viewer'.

Started automatically by OPEN_FACE_FIT_VIEWER.bat. To start it by hand instead:
Blender > Scripting workspace > open this text > Run Script, then press N > Face Fit.
"""
import json
import math
import os
import time
import bpy
from mathutils import Euler, Vector

SCENE = '06 - Face fit viewer'
BOOL = 'Face recess PREVIEW'
GENERIC = 'VIEW_Head_and_Neck_GENERIC_mesh'   # untouched generic head; every resize starts from it
MEAS_OBJ = 'VIEW_MEASUREMENTS'                # holds the numbers typed into the sidebar
VOXEL = 0.002
GHOST_ALPHA = 0.25
MODES = [('MEASURE', 'Head + measurement points'), ('SOLID', 'Both opaque'), ('FACE_GHOST', 'Transparent face'),
         ('HANDS_GHOST', 'Transparent hands'), ('CUT', 'Show cut only'), ('PRINT', 'Show print result')]
MEASURES = [  # property on VIEW_MEASUREMENTS, label, guide point a, guide point b, world axis, allowed ratio to generic
    ('Cheekbone_width_mm', '1 Cheekbones', 'CHEEK_L', 'CHEEK_R', 0, (0.75, 1.40)),
    ('Temple_width_mm', '2 Temple width', 'TEMPLE_L', 'TEMPLE_R', 0, (0.75, 1.40)),
    ('Eye_socket_width_mm', '3 Eye socket', 'EYE_L', 'EYE_R', 0, (0.75, 1.40)),
    ('Face_height_mm', '4 Face height', 'BROW', 'CHIN', 2, (0.75, 1.40)),
    ('Nose_projection_mm', '5 Nose projection', 'NOSE_TIP', 'NOSE_CHEEK', 1, (0.50, 1.90)),
    ('Head_width_mm', '6 Head width', 'HEAD_L', 'HEAD_R', 0, (0.80, 1.30)),
    ('Head_depth_mm', '7 Head depth', 'BROW', 'HEAD_BACK', 1, (0.80, 1.30)),
    ('Nose_bridge_depth_mm', '8 Bridge depth', 'NOSE_TIP', 'NASION', 1, (0.50, 2.00)),
    ('Socket_setback_mm', '9 Socket setback', 'BROW', 'EYE', 1, (0.40, 1.80)),
    ('Brow_to_nose_tip_mm', '10 Brow to tip', 'BROW', 'NOSE_TIP', 2, (0.70, 1.50)),
]   # a guide point named without _L/_R (NOSE_CHEEK, EYE) means the midpoint of the left and right points


def hands():
    return [o for o in (bpy.data.objects.get('VIEW_Left_Hand'), bpy.data.objects.get('VIEW_Right_Hand')) if o]


CUSTOM = 'VIEW_Custom_Model'                # a model the user loaded to replace the two hands


def custom_model():
    """The user's own model, when it is standing in for the hands; otherwise None."""
    scene = bpy.data.scenes.get(SCENE)
    ob = bpy.data.objects.get(CUSTOM)
    return ob if ob and scene and scene.get('custom_model') else None


def mask_parts():
    """The objects that make up the mask: the user's model, or the two hands."""
    ob = custom_model()
    return [ob] if ob else hands()


def side_of(ob):
    return 'Model' if ob.name == CUSTOM else ('Left' if 'Left' in ob.name else 'Right')


def bool_state():
    hs = mask_parts()
    return bool(hs) and all(BOOL in o.modifiers and o.modifiers[BOOL].show_viewport for o in hs)


def set_bool(state):
    extra = bpy.data.objects.get(CUSTOM)
    for o in hands() + ([extra] if extra else []):
        if BOOL in o.modifiers:
            o.modifiers[BOOL].show_viewport = state
            o.modifiers[BOOL].show_render = state


def set_mode(mode):
    scene = bpy.data.scenes.get(SCENE)
    head = bpy.data.objects.get('VIEW_Head_and_Neck')
    guides = bpy.data.collections.get('VIEW_Landmarks')
    if not scene or not head:
        return
    head.hide_viewport = head.hide_render = mode in ('CUT', 'PRINT')
    own = custom_model()
    for o in hands():
        o.hide_viewport = o.hide_render = own is not None or mode in ('MEASURE', 'PRINT')
    if own is not None:
        own.hide_viewport = own.hide_render = mode in ('MEASURE', 'PRINT')
    for name, ghost in (('VIEW_Head_material', 'FACE_GHOST'), ('VIEW_Hand_material', 'HANDS_GHOST')):
        mat = bpy.data.materials.get(name)
        if mat:
            mat.diffuse_color[3] = GHOST_ALPHA if mode == ghost else 1.0
    if guides:
        guides.hide_viewport = guides.hide_render = mode in ('CUT', 'PRINT')
    if mode == 'CUT':
        set_bool(True)
    marks = bpy.data.objects.get('VIEW_Thin_walls')
    if marks and mode == 'MEASURE':          # the red markers belong to the mask, which this view hides
        marks.hide_viewport = True
    scene['viewer_mode'] = mode
    try:
        update_print_helpers()        # shows or hides the print result and the orange previews
    except Exception as exc:
        print('Print preview note:', exc)


def guide_objects():
    coll = bpy.data.collections.get('VIEW_Landmarks')
    return {o['landmark']: o for o in coll.objects if 'landmark' in o} if coll else {}


def measure_points(pts):
    """The distances between a set of guide points, in mm (None if a point is missing)."""
    out = {}
    for key, _label, a, b, axis, _lim in MEASURES:
        try:
            pa = pts[a]
            pb = pts[b] if b in pts else (pts[b + '_L'] + pts[b + '_R']) / 2.0
            out[key] = abs(pa[axis] - pb[axis]) * 1000.0
        except KeyError:
            out[key] = None
    return out


def model_measurements():
    """Distances between the guide points as they sit on the model now."""
    return measure_points({k: o.matrix_world.translation for k, o in guide_objects().items()})


def typed_measurements():
    ob = bpy.data.objects.get(MEAS_OBJ)
    return {key: float(ob[key]) for key, *_ in MEASURES} if ob else {}


def built_measurements():
    head = bpy.data.objects.get('VIEW_Head_and_Neck')
    try:
        return json.loads(head['built_for_json'])
    except Exception:
        return {}


def estimated_keys():
    """Measurements still holding the placeholder they were given before the wearer measured them."""
    ob = bpy.data.objects.get(MEAS_OBJ)
    try:
        est = json.loads(ob['estimates_json'])
    except Exception:
        return set()
    return {k for k, v in est.items() if k in ob and abs(float(ob[k]) - v) < 0.05}


def in_sync():
    typed, built = typed_measurements(), built_measurements()
    return bool(typed) and all(abs(typed[k] - built.get(k, -1.0)) < 0.05 for k in typed)


# ---------------------------------------------------------------- head resize
def build_warp(gp, target):
    """Returns a function that reshapes generic-head coordinates (N x 3, metres) to the wearer's measurements.

    gp: guide points on the generic head.  target: the measurements in mm.
      left-right : x' = x * s(|x|, y, z); s equals the head-width ratio far from the face and passes
                   exactly through the cheekbone / temple / eye-socket / head-width ratios at their points.
      height     : one ratio between chin and nose tip, another between nose tip and brow (from face height and
                   brow-to-nose-tip), a milder ratio above and below, blended smoothly.
      front-back : head-depth ratio everywhere, a local stretch of the nose in front of the cheek plane, then a
                   smooth local correction that puts the nose bridge and the eye-socket edges at their depths.
    Fixed: nose tip (front-back), eye line (height), centre line (left-right).
    """
    import numpy as np
    base = measure_points(gp)
    ratio = {}
    for key, label, _a, _b, _axis, (lo, hi) in MEASURES:
        if base.get(key) is None or base[key] < 1.0:
            raise ValueError('A measurement point is missing from the model (%s).' % label)
        ratio[key] = target[key] / base[key]
        if not lo <= ratio[key] <= hi:
            raise ValueError('%s = %.1f mm is outside what the model can do (%.0f to %.0f mm). Check the number.'
                             % (label.split(' ', 1)[1], target[key], base[key] * lo, base[key] * hi))

    # left-right
    sigma = 0.030
    wkeys = [('CHEEK', 'Cheekbone_width_mm'), ('TEMPLE', 'Temple_width_mm'), ('EYE', 'Eye_socket_width_mm'), ('HEAD', 'Head_width_mm')]
    centres = np.array([[abs(gp[c + '_L'].x), gp[c + '_L'].y, gp[c + '_L'].z] for c, _ in wkeys])
    s0 = ratio['Head_width_mm']

    def kern(a, b):
        return np.exp(-((a[:, None, :] - b[None, :, :]) ** 2).sum(-1) / (2 * sigma ** 2))
    weights = np.linalg.solve(kern(centres, centres), np.array([ratio[k] for _, k in wkeys]) - s0)

    # height
    z_eye = (gp['EYE_L'].z + gp['EYE_R'].z) / 2.0
    zb, zc = gp['BROW'].z, gp['CHIN'].z
    blend = 0.010
    sh = (ratio['Head_width_mm'] + ratio['Head_depth_mm']) / 2.0
    grid = np.arange(zc - 0.5, zb + 0.5, 0.0005)

    def smooth(t):
        t = np.clip(t, 0.0, 1.0)
        return t * t * (3 - 2 * t)
    tip = gp['NOSE_TIP']
    zt = tip.z

    def cumulative(lo, hi):   # running integral of a smooth 0..1 window covering lo..hi
        w = smooth((grid - lo + blend) / (2 * blend)) * (1 - smooth((grid - hi + blend) / (2 * blend)))
        return np.concatenate([[0.0], np.cumsum((w[1:] + w[:-1]) * 0.5 * np.diff(grid))])
    cum_low, cum_up = cumulative(zc, zt), cumulative(zt, zb)

    def W(z):
        return np.stack([np.interp(z, grid, cum_low), np.interp(z, grid, cum_up)], axis=-1)
    upper = target['Brow_to_nose_tip_mm'] / 1000.0
    lower = target['Face_height_mm'] / 1000.0 - upper
    extra = np.linalg.solve(np.array([W(zb) - W(zt), W(zt) - W(zc)]), np.array([upper - sh * (zb - zt), lower - sh * (zt - zc)]))
    if min(sh + extra[0], sh + extra[1]) < 0.6 or max(sh + extra[0], sh + extra[1]) > 1.7:
        raise ValueError('Face height and Brow to nose tip do not fit together. Check both numbers.')

    # front-back
    yp = (gp['NOSE_CHEEK_L'].y + gp['NOSE_CHEEK_R'].y) / 2.0
    P = yp - tip.y
    eps = 0.003

    def ramp(t):
        t = np.maximum(t, 0.0)
        return t * t / (t + eps)

    def nose_weight(x, z):
        sz_ = np.where(z >= tip.z, 0.030, 0.012)
        return np.exp(-x ** 2 / (2 * 0.015 ** 2)) * np.exp(-(z - tip.z) ** 2 / (2 * sz_ ** 2))
    brow = gp['BROW']
    q = float(ramp(yp - brow.y) * nose_weight(np.float64(brow.x), np.float64(brow.z)) / ramp(P))
    D = gp['HEAD_BACK'].y - brow.y
    sd = (target['Head_depth_mm'] / 1000.0 - target['Nose_projection_mm'] / 1000.0 * q) / (D - P * q)
    A = (target['Nose_projection_mm'] / 1000.0 - sd * P) / float(ramp(P))
    if A < -0.8 * sd:
        raise ValueError('Nose projection is too small for this head depth. Check the numbers.')

    def depth_first(co):   # head depth + nose stretch; exact for nose projection and head depth
        x, y, z = co[:, 0], co[:, 1], co[:, 2]
        return tip.y + sd * (y - tip.y) - A * ramp(yp - y) * nose_weight(x, z) + A * float(ramp(P))

    # local correction: nose bridge and eye-socket edges go to their measured depths;
    # nose tip, cheek plane and brow are pinned so the measurements above stay exact
    sigma_d = 0.020
    names = ['NASION', 'EYE_L', 'EYE_R', 'NOSE_TIP', 'NOSE_CHEEK_L', 'NOSE_CHEEK_R', 'BROW']
    pins = np.array([tuple(gp[n]) for n in names], dtype=float)
    y1 = depth_first(pins)
    want = y1.copy()
    want[0] = y1[3] + target['Nose_bridge_depth_mm'] / 1000.0
    want[1] = want[2] = y1[6] + target['Socket_setback_mm'] / 1000.0
    if np.abs(want - y1).max() > 0.015:
        raise ValueError('Nose bridge depth or Socket setback is too far from the rest of the face. Check both numbers.')

    def kern_d(a):
        return np.exp(-((a[:, None, :] - pins[None, :, :]) ** 2).sum(-1) / (2 * sigma_d ** 2))
    wy = np.linalg.solve(kern_d(pins), want - y1)
    W_eye = W(z_eye)

    def warp(co):
        co = np.asarray(co, dtype=float).reshape(-1, 3)
        x, z = co[:, 0], co[:, 2]
        s = s0 + kern(np.stack([np.abs(x), co[:, 1], z], axis=1), centres) @ weights
        out = np.empty_like(co)
        out[:, 0] = x * s
        out[:, 1] = depth_first(co) + kern_d(co) @ wy
        out[:, 2] = z_eye + sh * (z - z_eye) + (W(z) - W_eye) @ extra
        return out
    warp.info = {'ratio': ratio, 'depth_scale': float(sd), 'height_scale_chin_to_nose': float(sh + extra[0]),
                 'height_scale_nose_to_brow': float(sh + extra[1]), 'other_height_scale': float(sh),
                 'depth_corrections_mm': {n: round(float(v) * 1000, 1) for n, v in zip(names, want - y1)}}
    return warp


def resize_head(context):
    """Rebuilds the head, the guide points and the recess cutter from the numbers in the sidebar."""
    import numpy as np
    head = bpy.data.objects.get('VIEW_Head_and_Neck')
    cutter = bpy.data.objects.get('VIEW_Face_Cutter')
    generic = bpy.data.meshes.get(GENERIC)
    guides = guide_objects()
    target = typed_measurements()
    if not (head and cutter and generic and target):
        raise ValueError('The viewer file is incomplete, so the head cannot be resized.')
    if head.get('scan_file'):
        raise ValueError('A face scan is the head, so the measurements are not used. Click Back to measured head first.')
    gp = {k: Vector(o['generic_location']) for k, o in guides.items() if 'generic_location' in o}
    warp = build_warp(gp, target)
    n = len(generic.vertices)
    if len(head.data.vertices) != n:
        raise ValueError('The head mesh was edited by hand, so it cannot be resized.')
    co = np.empty(n * 3)
    generic.vertices.foreach_get('co', co)
    new = warp(co)
    after = measure_points({k: Vector(warp([tuple(p)])[0]) for k, p in gp.items()})
    worst = max(abs(after[k] - target[k]) for k in target)
    if not np.isfinite(new).all() or worst > 0.05:
        raise ValueError('The resize did not reach the numbers (off by %.2f mm). Nothing was changed.' % worst)

    head.data.vertices.foreach_set('co', new.ravel())
    head.data.update()
    for k, o in guides.items():
        if k in gp:
            o.location = Vector(warp([tuple(gp[k])])[0])

    # recess cutter: a fresh 2 mm voxel copy of the resized head
    tmp = bpy.data.objects.new('tmp_cut', head.data.copy())
    context.scene.collection.objects.link(tmp)
    rm = tmp.modifiers.new('vox', 'REMESH')
    rm.mode = 'VOXEL'
    rm.voxel_size = VOXEL
    rm.use_smooth_shade = True
    dg = context.evaluated_depsgraph_get()
    dg.update()
    cut_me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    tmpdata = tmp.data
    bpy.data.objects.remove(tmp)
    bpy.data.meshes.remove(tmpdata)
    if len(cut_me.vertices) < 20000:
        bpy.data.meshes.remove(cut_me)
        raise ValueError('The recess shape could not be rebuilt. Close Blender without saving and try again.')
    old = cutter.data
    cutter.data = cut_me
    bpy.data.meshes.remove(old)
    cut_me.name = 'VIEW_Face_Cutter_mesh'

    head['calibrated'] = 1
    head['built_for_json'] = json.dumps(target)
    head['calibration_status'] = 'Resized from the generic head to the measurements in the Face Fit sidebar.'
    return warp.info


def hand_dimensions(context):
    """Width (X), height (Z), depth (Y) of each hand and of the pair, in mm, as currently displayed."""
    depsgraph = context.evaluated_depsgraph_get()
    results, corners = {}, []

    def size(pts):
        lo = [min(p[i] for p in pts) for i in range(3)]
        hi = [max(p[i] for p in pts) for i in range(3)]
        return {'width': (hi[0] - lo[0]) * 1000, 'height': (hi[2] - lo[2]) * 1000, 'depth': (hi[1] - lo[1]) * 1000}

    for ob in mask_parts():
        ev = ob.evaluated_get(depsgraph)
        pts = [ev.matrix_world @ Vector(c) for c in ev.bound_box]
        results[side_of(ob)] = size(pts)
        corners += pts
    if corners:
        results['Pair'] = size(corners)
    return results


# ---------------------------------------------------------------- print preparation
VERSION = '0.8.1'
EXPORT_DIR = 'print_export'            # created next to the .blend
THIN_LIMITS_MM = (0.8, 1.2, 2.0)       # wall thicknesses reported; the middle one is drawn in red
SMALL_PIECE_CM3 = 0.5                  # loose pieces smaller than this are left out of an export
FIT_SHELL_MM = 3.0                     # thickness of the fit-test shell
FIT_EYE_HALF = (0.024, 0.021)           # the fit-test shell is always open this far round each eye (half width, half height, metres)
FIT_KEEP_VOXEL = 0.0025                # resolution of the 'contact areas only' region of the fit-test shell (metres)
THIN_OBJ = 'VIEW_Thin_walls'
HELPERS = 'VIEW_Print_helpers'          # collection of orange preview shapes
RESULT_PREFIX = 'VIEW_Print_result'    # the parts as last checked, shown by 'Show print result'
SLOT_MM = (27.0, 4.0)                  # strap slot for 1 inch (25.4 mm) webbing: length, width
NOSTRIL_OFFSET = (0.0, 0.010, -0.011)  # from the nose-tip guide point to the base of the nostrils (metres)
NOSTRIL_WARN_MM = 6.0                  # warn when a part comes closer than this to the nostrils
OVERLAP_LIMIT_CM3 = 0.05               # hands sharing more space than this are treated as colliding
SHELL_VOXEL = 0.0008                   # resolution used to hollow a part (metres)
SKEW_REACH = 0.075                     # the lean that joins the index fingers fades out over this height (metres)
THUMB_TOUCH = 0.001                    # thumbs closer than this are fused as well when joining (metres)
PRINT_OPTIONS = ('join', 'join_overlap', 'strap', 'strap_style', 'cord_hole', 'strap_depth', 'strap_height', 'strap_inset', 'nostril_gap', 'shell', 'shell_wall',
                 'eye', 'eye_width', 'eye_height', 'eye_spacing', 'eye_up', 'strap_top', 'strap_top_x', 'strap_top_inset',
                 'brace', 'brace_size', 'brace_up', 'brace_back', 'pads', 'pad_size', 'pad_depth', 'pad_brow_up', 'pad_cheek_x',
                 'pad_cheek_down', 'drain', 'drain_size', 'infill', 'bed', 'bed_x', 'bed_y', 'bed_z', 'orient')
BEDS = {'MK4': ('Prusa MK4 / MK3S+', 250, 210, 210), 'CORE': ('Prusa CORE One', 250, 220, 270), 'MINI': ('Prusa MINI+', 180, 180, 180),
        'XL': ('Prusa XL', 360, 360, 360), 'CUSTOM': ('Other (type the size)', 0, 0, 0)}
SIGHT_CONE_DEG = 30.0                  # the sight check looks at everything within this angle of straight ahead
SHELL_SKIN_CM = 0.12                   # outer skin a slicer prints solid, used for the weight estimate (1.2 mm)
PLA_G_CM3 = 1.24
DEFAULT_SLIDERS = {'Wrap_mm': 15.0, 'Nest_mm': 16.0, 'Clearance_mm': 5.0, 'Wrist_trim_mm': 0.0, 'Cut_smooth_mm': 0.0}
PRINT_KEYS = ('Wrap_mm', 'Nest_mm', 'Clearance_mm', 'Cut_smooth_mm', 'Wrist_trim_mm')


def print_signature():
    """The settings a print check depends on, to tell when a stored result is out of date."""
    ctrl = bpy.data.objects.get('VIEW_FIT_CONTROL')
    sig = {k: round(float(ctrl[k]), 3) for k in PRINT_KEYS if ctrl and k in ctrl}
    sig.update({k: round(v, 2) for k, v in built_measurements().items()})
    for side in ('Left', 'Right'):
        drag = bpy.data.objects.get('VIEW_THUMB_%s_DRAG' % side)
        if drag:
            sig['thumb_' + side] = [round(c, 5) for c in drag.location]
    ps = print_settings()
    if ps is not None:
        for key in PRINT_OPTIONS:
            value = getattr(ps, key)
            sig[key] = bool(value) if isinstance(value, bool) else value if isinstance(value, str) else round(float(value), 2)
    head = bpy.data.objects.get('VIEW_Head_and_Neck')
    if head and head.get('scan_file'):
        sig['scan'] = head.get('scan_sig', '')
    own, ms = custom_model(), model_settings()
    if own is not None and ms is not None:
        sig['model'] = [own.get('source_file', '')] + [round(float(getattr(ms, k)), 2) for k in MODEL_KEYS]
    return sig


def world_arrays(ob, depsgraph):
    """An object's displayed geometry in world space: (vertices N x 3 in metres, triangles M x 3)."""
    import numpy as np
    ev = ob.evaluated_get(depsgraph)
    me = ev.to_mesh()
    n = len(me.vertices)
    co = np.empty(n * 3)
    me.vertices.foreach_get('co', co)
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
    me.loop_triangles.foreach_get('vertices', tri)
    mat = np.array(ev.matrix_world)
    ev.to_mesh_clear()
    return co.reshape(-1, 3) @ mat[:3, :3].T + mat[:3, 3], tri.reshape(-1, 3)


def analyse_solid(co, tri):
    """Checks one mesh for printing. Returns the triangles to keep and a dict of facts.

    open_edges counts edges used by an odd number of triangles: a hole in the surface (0 means watertight).
    pinched_edges counts edges shared by four or more triangles: two parts of the surface touching along a
    tiny edge. Those are watertight and slicers handle them. Loose pieces smaller than SMALL_PIECE_CM3 are dropped; larger extra pieces are kept and counted.
    """
    import numpy as np
    n = len(co)
    e = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    e.sort(axis=1)
    uniq, counts = np.unique(e[:, 0].astype(np.int64) * n + e[:, 1], return_counts=True)
    open_edges = int((counts % 2 == 1).sum())
    pinched_edges = int(((counts % 2 == 0) & (counts > 2)).sum())
    parent = list(range(n))                     # union-find over the edges -> connected pieces
    for x, y in zip((uniq // n).tolist(), (uniq % n).tolist()):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        while parent[y] != y:
            parent[y] = parent[parent[y]]
            y = parent[y]
        if x < y:
            parent[y] = x
        elif y < x:
            parent[x] = y
    lab = np.array(parent)
    for _ in range(64):
        nxt = lab[lab]
        if (nxt == lab).all():
            break
        lab = nxt
    v = co[tri]
    signed = np.einsum('ij,ij->i', v[:, 0], np.cross(v[:, 1], v[:, 2])) / 6.0
    tri_lab = lab[tri[:, 0]]
    vol = np.bincount(tri_lab, weights=signed, minlength=n)
    pieces = np.unique(tri_lab)
    signed_cm3 = vol[pieces] * 1e6                 # negative = a hollow space inside the part
    piece_cm3 = np.abs(signed_cm3)
    main = pieces[int(signed_cm3.argmax())]
    keep_piece = (piece_cm3 >= SMALL_PIECE_CM3) | (pieces == main)
    hollow = signed_cm3 < 0
    keep = np.isin(tri_lab, pieces[keep_piece])
    kept = tri[keep]
    pts = co[np.unique(kept)]
    size = (pts.max(0) - pts.min(0)) * 1000.0
    area = 0.5 * np.linalg.norm(np.cross(v[keep, 1] - v[keep, 0], v[keep, 2] - v[keep, 0]), axis=1).sum()
    facts = {'open_edges': open_edges, 'pinched_edges': pinched_edges, 'pieces_kept': int((keep_piece & ~hollow).sum()), 'cavities': int((keep_piece & hollow).sum()),
             'pieces_dropped': int((~keep_piece).sum()),
             'dropped_cm3': float(piece_cm3[~keep_piece].sum()), 'volume_cm3': float(signed_cm3[keep_piece].sum()),
             'area_cm2': float(area * 1e4), 'triangles': int(len(kept)),
             'width_mm': float(size[0]), 'height_mm': float(size[2]), 'depth_mm': float(size[1])}
    return kept, facts


def wall_thickness(co, tri, samples=40000):
    """Samples the wall thickness: from points on the surface, straight inward to the far side.

    Returns ({limit_mm: area in cm2 thinner than it}, points and normals of the samples under the middle limit,
    and the search tree built for the mesh).
    """
    import numpy as np
    from mathutils.bvhtree import BVHTree
    v = co[tri]
    fn = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])          # length = 2 x triangle area
    vn = np.zeros_like(co)
    varea = np.zeros(len(co))
    half = 0.5 * np.linalg.norm(fn, axis=1)
    for i in range(3):
        np.add.at(vn, tri[:, i], fn)
        np.add.at(varea, tri[:, i], half / 3.0)
    used = np.unique(tri)
    length = np.linalg.norm(vn[used], axis=1)
    used = used[length > 0]
    vn[used] /= np.linalg.norm(vn[used], axis=1)[:, None]
    rng = np.random.default_rng(0)
    idx = used if len(used) <= samples else rng.choice(used, samples, replace=False)
    tree = BVHTree.FromPolygons(co.tolist(), tri.tolist())
    thick = np.full(len(idx), 1.0)
    for j, i in enumerate(idx.tolist()):
        p, nrm = Vector(co[i]), Vector(vn[i])
        hit = tree.ray_cast(p - nrm * 2e-5, -nrm)
        if hit[0] is not None:
            thick[j] = hit[3] + 2e-5
    weight = varea[idx]
    total = float(varea[used].sum()) * 1e4
    areas = {lim: total * float(weight[thick < lim / 1000.0].sum() / weight.sum()) for lim in THIN_LIMITS_MM}
    thin = thick < THIN_LIMITS_MM[1] / 1000.0
    return areas, co[idx[thin]], vn[idx[thin]], tree


def show_thin_points(context, points, normals):
    """Draws a small red marker on every sampled spot thinner than the middle limit."""
    import numpy as np
    old = bpy.data.objects.get(THIN_OBJ)
    if old:
        data = old.data
        bpy.data.objects.remove(old)
        if data and data.users == 0:
            bpy.data.meshes.remove(data)
    if len(points) == 0:
        return
    if len(points) > 6000:
        pick = np.random.default_rng(0).choice(len(points), 6000, replace=False)
        points, normals = points[pick], normals[pick]
    ref = np.where(np.abs(normals[:, [2]]) < 0.9, np.array([[0.0, 0.0, 1.0]]), np.array([[1.0, 0.0, 0.0]]))
    a = np.cross(normals, ref)
    a /= np.linalg.norm(a, axis=1)[:, None]
    b = np.cross(normals, a)
    c = points + normals * 0.0003
    r = 0.0012
    verts = np.concatenate([c + a * r, c - a * r * 0.5 + b * r * 0.87, c - a * r * 0.5 - b * r * 0.87])
    k = len(points)
    faces = np.stack([np.arange(k), np.arange(k) + k, np.arange(k) + 2 * k], axis=1)
    me = bpy.data.meshes.new(THIN_OBJ + '_mesh')
    me.from_pydata(verts.tolist(), [], faces.tolist())
    mat = bpy.data.materials.get('VIEW_Thin_material') or bpy.data.materials.new('VIEW_Thin_material')
    mat.diffuse_color = (1.0, 0.05, 0.05, 1.0)
    me.materials.append(mat)
    ob = bpy.data.objects.new(THIN_OBJ, me)
    ob.hide_select = True
    ob['note'] = 'Red markers: wall thinner than %.1f mm at the last check. Rebuilt by Check wall thickness.' % THIN_LIMITS_MM[1]
    coll = bpy.data.collections.get('VIEW_Model') or context.scene.collection
    coll.objects.link(ob)


def turned(co, orient):
    """Vertices turned for printing: as posed, or lying with the face side down or up."""
    import numpy as np
    if orient == 'BACK_DOWN':                # the side that faces the wearer (+Y) goes on the bed
        return np.stack([co[:, 0], co[:, 2], -co[:, 1]], axis=1)
    if orient == 'FRONT_DOWN':               # the front of the mask (-Y) goes on the bed
        return np.stack([co[:, 0], -co[:, 2], co[:, 1]], axis=1)
    return co


def write_3mf(path, items):
    """A 3MF file in millimetres. items: [(name, vertices in metres, triangles)]; each sits on Z = 0, centred."""
    import zipfile
    import numpy as np
    objects, build = [], []
    for i, (name, co, tri) in enumerate(items, 1):
        used = np.unique(tri)
        remap = np.full(len(co), -1, dtype=np.int64)
        remap[used] = np.arange(len(used))
        pts = co[used]
        lo, hi = pts.min(0), pts.max(0)
        pts = (pts - np.array([(lo[0] + hi[0]) / 2.0, (lo[1] + hi[1]) / 2.0, lo[2]])) * 1000.0
        verts = ''.join('<vertex x="%.4f" y="%.4f" z="%.4f"/>' % tuple(q) for q in pts.tolist())
        tris = ''.join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(q) for q in remap[tri].tolist())
        objects.append('<object id="%d" type="model" name="%s"><mesh><vertices>%s</vertices><triangles>%s</triangles></mesh></object>' % (i, name, verts, tris))
        build.append('<item objectid="%d"/>' % i)
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" '
             'xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02"><resources>%s</resources><build>%s</build></model>'
             % (''.join(objects), ''.join(build)))
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                   '<Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr('_rels/.rels', '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr('3D/3dmodel.model', model)


def write_part(folder, stem, co, tri):
    """Writes one part in the chosen orientation and file format(s). Returns the file names written."""
    ps = print_settings()
    orient = ps.orient if ps is not None else 'AS_POSED'
    fmt = ps.file_format if ps is not None else 'STL'
    co = turned(co, orient)
    names = []
    if fmt in ('STL', 'BOTH'):
        write_stl(os.path.join(folder, stem + '.stl'), co, tri)
        names.append(stem + '.stl')
    if fmt in ('3MF', 'BOTH'):
        write_3mf(os.path.join(folder, stem + '.3mf'), [(stem, co, tri)])
        names.append(stem + '.3mf')
    return names


def write_stl(path, co, tri):
    """Binary STL in millimetres (the model is in metres), moved so it sits on Z = 0 centred on the origin."""
    import numpy as np
    pts = co[np.unique(tri)]
    lo, hi = pts.min(0), pts.max(0)
    origin = np.array([(lo[0] + hi[0]) / 2.0, (lo[1] + hi[1]) / 2.0, lo[2]])
    v = ((co[tri] - origin) * 1000.0).astype('<f4')
    nrm = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    length = np.linalg.norm(nrm, axis=1)
    length[length == 0] = 1.0
    rec = np.zeros(len(tri), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    rec['n'] = nrm / length[:, None]
    rec['v'] = v
    with open(path, 'wb') as fh:
        fh.write(b'Hand mask face fit - millimetres'.ljust(80, b' '))
        fh.write(np.uint32(len(tri)).tobytes())
        fh.write(rec.tobytes())


def print_state(context):
    """Hands as they would be printed: recess and wrist trim applied. Returns what to restore afterwards."""
    scene = bpy.data.scenes[SCENE]
    mode, cut = scene.get('viewer_mode', 'SOLID'), bool_state()
    hidden = any(o.hide_viewport for o in mask_parts())
    if hidden:
        set_mode('SOLID')
    set_bool(True)
    context.view_layer.update()
    return mode, cut, hidden


def restore_state(context, before):
    mode, cut, hidden = before
    if hidden:
        set_mode(mode)
    set_bool(cut)
    context.view_layer.update()


# ---- print options: join, strap slots, nostril gap, shell -------------------------------------------------
def print_settings():
    scene = bpy.data.scenes.get(SCENE)
    return getattr(scene, 'fv_print', None) if scene else None


def _basis(hand):
    """Vertices of a hand as sculpted, in the hand's own coordinates (N x 3, metres)."""
    import numpy as np
    co = np.empty(len(hand.data.vertices) * 3)
    hand.data.vertices.foreach_get('co', co)
    return co.reshape(-1, 3)


def join_point(basis):
    """Where the two index fingertips come closest: (midpoint in hand coordinates, gap in metres)."""
    import numpy as np
    left, right = basis['Left'], basis['Right']
    a = left[(left[:, 2] > 1.60) & (np.abs(left[:, 0]) < 0.012)]
    b = right[(right[:, 2] > 1.60) & (np.abs(right[:, 0]) < 0.012)]
    if len(a) == 0 or len(b) == 0:
        return None
    b = b[::max(1, len(b) // 6000)]
    best = (1e9, None, None)
    for start in range(0, len(a), 400):
        chunk = a[start:start + 400]
        d = np.linalg.norm(chunk[:, None, :] - b[None, :, :], axis=2)
        i = np.unravel_index(int(d.argmin()), d.shape)
        if d[i] < best[0]:
            best = (float(d[i]), chunk[i[0]], b[i[1]])
    return (best[1] + best[2]) / 2.0, best[0]


def _helper(name, kind):
    """A see-through orange preview shape (unit sphere or unit cube), created on first use."""
    import bmesh
    ob = bpy.data.objects.get(name)
    if ob:
        return ob
    scene = bpy.data.scenes[SCENE]
    coll = bpy.data.collections.get(HELPERS)
    if coll is None:
        coll = bpy.data.collections.new(HELPERS)
        scene.collection.children.link(coll)
    me = bpy.data.meshes.new(name + '_mesh')
    bm = bmesh.new()
    if kind == 'SPHERE':
        bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=16, radius=1.0)
    elif kind == 'CYLINDER':                # unit diameter and length, axis along Y, so it needs no rotation
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.5, radius2=0.5, depth=1.0)
        for v in bm.verts:
            v.co = Vector((v.co.x, -v.co.z, v.co.y))   # a quarter turn about X (a swap would mirror it inside out)
    else:
        bmesh.ops.create_cube(bm, size=1.0)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = kind == 'SPHERE'
    mat = bpy.data.materials.get('VIEW_Print_helper_material') or bpy.data.materials.new('VIEW_Print_helper_material')
    mat.diffuse_color = (1.0, 0.45, 0.0, 0.55)
    me.materials.append(mat)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.hide_select = True
    ob.hide_render = True
    ob['note'] = 'Preview of a print option. The real cut or join is made by Check for printing and by the exports.'
    return ob


def update_print_helpers(context=None):
    """Places the orange preview shapes for the print options. Safe to call at any time."""
    scene = bpy.data.scenes.get(SCENE)
    ps = print_settings()
    hs = {('Left' if 'Left' in o.name else 'Right'): o for o in hands()}
    if not scene or ps is None or len(hs) != 2:
        return
    in_result = scene.get('viewer_mode') == 'PRINT'
    guides = guide_objects()
    own = custom_model()
    if own is not None:
        _custom_helpers(ps, own, in_result, guides)
    else:
        _hand_helpers(ps, hs, in_result, guides)

    _extra_helpers(ps, in_result, guides, own, hs)
    ob = _helper('VIEW_Print_vent', 'SPHERE')
    if 'NOSE_TIP' in guides:
        ob.location = guides['NOSE_TIP'].matrix_world.translation + Vector(NOSTRIL_OFFSET)
    g = max(ps.nostril_gap, 0.1) / 1000.0
    ob.scale = (g * 1.6, g, g)
    ob.hide_viewport = ps.nostril_gap < 0.05 or in_result
    for o in bpy.data.objects:
        if o.name.startswith(RESULT_PREFIX):
            o.hide_viewport = o.hide_render = not in_result
    thin = bpy.data.objects.get(THIN_OBJ)
    if thin and in_result:
        thin.hide_viewport = False


def eye_line(guides=None):
    """Height and depth of the eyes on the model: (z, y) in metres."""
    g = guides if guides is not None else guide_objects()
    if 'EYE_L' in g:
        p = g['EYE_L'].matrix_world.translation
        return p.z, p.y
    return 1.5525, -0.1217


def pad_spots(ps, guides):
    """Centres of the three padding pockets on the face surface: forehead, left cheek, right cheek."""
    tree, (lo, hi) = _head_tree()
    eye_z, _y = eye_line(guides)
    brow_z = guides['BROW'].matrix_world.translation.z if 'BROW' in guides else eye_z + 0.02
    spots = []
    for x, z in ((0.0, brow_z + ps.pad_brow_up / 1000.0), (ps.pad_cheek_x / 1000.0, eye_z - ps.pad_cheek_down / 1000.0),
                 (-ps.pad_cheek_x / 1000.0, eye_z - ps.pad_cheek_down / 1000.0)):
        hit = tree.ray_cast(Vector((x, float(lo[1]) - 0.1, z)), Vector((0.0, 1.0, 0.0)))
        spots.append((x, hit[0].y if hit[0] is not None else float(lo[1]), z))
    return spots


def _extra_helpers(ps, in_result, guides, own, hs):
    """Previews for the eye openings, padding pockets, top strap slots and the bridge at the join."""
    import numpy as np
    eye_z, eye_y = eye_line(guides)
    for side, sgn in (('L', 1.0), ('R', -1.0)):
        ob = _helper('VIEW_Print_eye_' + side, 'SPHERE')
        ob.location = (sgn * ps.eye_spacing / 2000.0, eye_y, eye_z + ps.eye_up / 1000.0)
        ob.scale = (ps.eye_width / 2000.0, 0.25, ps.eye_height / 2000.0)
        ob.hide_viewport = (not ps.eye) or in_result
    for i, (x, y, z) in enumerate(pad_spots(ps, guides)):
        ob = _helper('VIEW_Print_pad_%d' % i, 'SPHERE')
        r = ps.pad_size / 2000.0
        ob.location = (x, y, z)
        ob.scale = (r, ps.pad_depth / 1000.0 + 0.004, r)
        ob.hide_viewport = (not ps.pads) or in_result
    world = _cache.get('own_world') if own is not None else None
    for side, sgn in (('Left', 1.0), ('Right', -1.0)):
        ob = _helper('VIEW_Print_topslot_' + side, 'CUBE')
        co = world if own is not None else _basis(hs[side])
        ob.parent = None if own is not None else hs[side]
        x = sgn * ps.strap_top_x / 1000.0
        band = co[np.abs(co[:, 0] - x) < 0.002] if co is not None else []
        if len(band):
            top = float(band[:, 2].max())
            near = band[band[:, 2] > top - 0.03]
            ob.location = (x, float((near[:, 1].min() + near[:, 1].max()) / 2.0), top - ps.strap_top_inset / 1000.0 - SLOT_MM[1] / 2000.0)
            ob.scale = (SLOT_MM[0] / 1000.0, 0.30, SLOT_MM[1] / 1000.0)
        ob.hide_viewport = (not ps.strap_top) or in_result or not len(band)
    ob = _helper('VIEW_Print_brace', 'SPHERE')
    found = _cache.get('join_found') if own is None else None
    if found:
        ob.parent = hs['Left']
        ob.location = Vector(found[0]) + Vector((0.0, ps.brace_back / 1000.0, ps.brace_up / 1000.0))
        s = ps.brace_size / 1000.0
        ob.scale = (s, s / 2.0, s / 2.0)
    ob.hide_viewport = own is not None or not (ps.join and ps.brace) or in_result or not found


def _evaluated_local(ob):
    """Vertices of an object after its modifiers (Wrap bend, wrist trim, recess preview), in its own coordinates."""
    import numpy as np
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ob.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        co = np.empty(len(me.vertices) * 3)
        me.vertices.foreach_get('co', co)
    finally:
        ev.to_mesh_clear()
    return co.reshape(-1, 3)


def strap_helper(side):
    """Name of the preview shape that makes the side strap cut on this side: the 1 inch slot or the cord hole."""
    ps = print_settings()
    return ('VIEW_Print_cord_' if ps is not None and ps.strap_style == 'CORD' else 'VIEW_Print_slot_') + side


def _place_strap(ps, side, sgn, co, z, parent, hidden):
    """Places the side strap cut for one side. co: vertices near the strap height, in the parent's coordinates.

    The cut runs front to back. Cut depth 0 goes right through; otherwise it is a blind pocket that far in from
    the back (the face side, +Y), so nothing shows on the front."""
    import numpy as np
    slot, cord = _helper('VIEW_Print_slot_' + side, 'CUBE'), _helper('VIEW_Print_cord_' + side, 'CYLINDER')
    use_cord = ps.strap_style == 'CORD'
    for ob in (slot, cord):
        ob.parent = parent
    ob = cord if use_cord else slot
    other = slot if use_cord else cord
    other.hide_viewport = True
    if hidden or not len(co):
        ob.hide_viewport = True
        return
    half_w = (ps.cord_hole if use_cord else SLOT_MM[1]) / 2000.0
    half_h = (ps.cord_hole / 2000.0) if use_cord else SLOT_MM[0] / 2000.0
    x_out = float((co[:, 0] * sgn).max())
    x = sgn * (x_out - ps.strap_inset / 1000.0 - half_w)
    near = co[(np.abs(co[:, 0] - x) < half_w + 0.002) & (np.abs(co[:, 2] - z) < half_h + 0.002)]
    if not len(near):
        near = co
    y_front, y_back = float(near[:, 1].min()), float(near[:, 1].max())
    inside = co[(np.abs(co[:, 0] - x) < half_w) & (np.abs(co[:, 2] - z) < half_h)]
    if len(inside):                                          # the back is curved: measure from its typical depth over the cut,
        mid = (float(inside[:, 1].min()) + float(inside[:, 1].max())) / 2.0     # not from its furthest-back point
        back = inside[inside[:, 1] > mid]
        if len(back):
            y_back = float(np.median(back[:, 1]))
    if ps.strap_depth < 0.05:                               # right through
        y0, y1 = y_front - 0.15, y_back + 0.15
    else:                                                    # blind, from the back
        y0, y1 = y_back - ps.strap_depth / 1000.0, y_back + 0.05
    ob.location = (x, (y0 + y1) / 2.0, z)
    ob.scale = (2 * half_w, y1 - y0, 2 * half_h)
    ob.hide_viewport = False


def _custom_helpers(ps, own, in_result, guides):
    """Strap-slot previews on the user's own model: one through each outer edge."""
    import numpy as np
    join = bpy.data.objects.get('VIEW_Print_join')
    if join:
        join.hide_viewport = True
    mat = np.array(own.matrix_basis)
    co = _basis(own) @ mat[:3, :3].T + mat[:3, 3]
    _cache['own_world'] = co
    eye_z = guides['EYE_L'].matrix_world.translation.z if 'EYE_L' in guides else 1.5525
    z = eye_z + ps.strap_height / 1000.0
    band = co[abs(co[:, 2] - z) < 0.002]
    wide = co[abs(co[:, 2] - z) < SLOT_MM[0] / 2000.0 + 0.002]
    for side, sgn in (('Left', 1.0), ('Right', -1.0)):
        edge = wide[wide[:, 0] * sgn > 0] if len(wide) else wide
        _place_strap(ps, side, sgn, edge, z, None, (not ps.strap) or in_result or not len(band))


def _hand_helpers(ps, hs, in_result, guides):
    basis = {side: _basis(ob) for side, ob in hs.items()}
    found = join_point(basis)
    _cache['join_found'] = found
    ob = _helper('VIEW_Print_join', 'SPHERE')
    ob.parent = hs['Left']
    if found:
        ob.location = Vector(found[0])
        ob.scale = (0.003, 0.003, 0.003)        # a marker only: the join adds no material
    ob.hide_viewport = (not ps.join) or in_result or not found

    eye_z = guides['EYE_L'].matrix_world.translation.z if 'EYE_L' in guides else 1.5525
    for side, hand in hs.items():
        sgn = 1.0 if side == 'Left' else -1.0
        co = basis[side]
        z = eye_z + ps.strap_height / 1000.0 - hand.location.z
        band = co[abs(co[:, 2] - z) < 0.002]
        if ps.strap and len(band):
            co = _evaluated_local(hand)      # as shown, after Wrap and the other bends, so the depth is measured from the real back
            band = co[abs(co[:, 2] - z) < 0.002]
        wide = co[abs(co[:, 2] - z) < SLOT_MM[0] / 2000.0 + 0.002] if len(band) else band
        _place_strap(ps, side, sgn, wide, z, hand, (not ps.strap) or in_result or not len(band))


def _print_changed(self, context):
    try:
        update_print_helpers(context)
    except Exception as exc:
        print('Print preview note:', exc)


def mesh_from_arrays(name, co, tri):
    import numpy as np
    used = np.unique(tri)
    remap = np.full(len(co), -1, dtype=np.int64)
    remap[used] = np.arange(len(used))
    t = remap[tri].astype(np.int32)
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(used))
    me.vertices.foreach_set('co', co[used].astype(np.float32).ravel())
    me.loops.add(t.size)
    me.loops.foreach_set('vertex_index', t.ravel())
    me.polygons.add(len(t))
    me.polygons.foreach_set('loop_start', np.arange(len(t), dtype=np.int32) * 3)
    me.polygons.foreach_set('loop_total', np.full(len(t), 3, dtype=np.int32))
    me.update(calc_edges=True)
    return me


def box_mesh(name, lo, hi):
    x0, y0, z0 = lo
    x1, y1, z1 = hi
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [],
                   [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    return me


def build_print_parts(context):
    """Builds the solids exactly as they will be exported, with every print option applied.

    Order: wrist trim, the lean that joins the index fingers, recess, nostril gap, strap slots, overlap trim
    or union, shell.
    Returns ([[label, file stem, vertices, triangles, solid volume before shelling or None]], info dict).
    """
    import numpy as np
    from mathutils import Matrix
    scene = bpy.data.scenes[SCENE]
    ps = print_settings()
    update_print_helpers(context)
    before = print_state(context)
    temp, temp_meshes, temp_volumes = [], [], []
    info = {'join': bool(ps.join), 'strap': bool(ps.strap), 'nostril_gap_mm': float(ps.nostril_gap), 'shell': bool(ps.shell),
            'shell_wall_mm': float(ps.shell_wall), 'overlap_trimmed': False}
    parts = []
    try:
        solver = mask_parts()[0].modifiers[BOOL].solver
        cutter = bpy.data.objects['VIEW_Face_Cutter']

        def link(ob):
            context.scene.collection.objects.link(ob)
            temp.append(ob)
            return ob

        def static_copy(name, source):       # the object's displayed shape, frozen
            ev = source.evaluated_get(context.evaluated_depsgraph_get())
            me = bpy.data.meshes.new_from_object(ev)
            temp_meshes.append(me)
            ob = bpy.data.objects.new(name, me)
            ob.matrix_world = source.matrix_world.copy()
            return link(ob)

        def shared(name, other):             # a second object using the same frozen mesh, without its modifiers
            ob = bpy.data.objects.new(name, other.data)
            ob.matrix_world = other.matrix_world.copy()
            return link(ob)

        def visible_helper(name, scale=None):  # a preview shape as a real, visible operand at its true position
            src = bpy.data.objects[name]
            ob = bpy.data.objects.new('tmp_print_' + name, src.data)
            parent = src.parent.matrix_world if src.parent else Matrix.Identity(4)
            ob.matrix_world = parent @ Matrix.LocRotScale(src.location, None, scale or src.scale)
            return link(ob)

        def extras(target):                  # eye openings, top strap slots and padding pockets, on {side: object}
            obs = list({id(o): o for o in target.values()}.values())
            if ps.eye:
                for side in ('L', 'R'):
                    opening = visible_helper('VIEW_Print_eye_' + side)
                    for ob in obs:
                        boolean(ob, 'DIFFERENCE', opening)
            if ps.strap_top:
                cut = 0
                for side, ob in target.items():
                    if not bpy.data.objects['VIEW_Print_topslot_' + side].hide_viewport:
                        boolean(ob, 'DIFFERENCE', visible_helper('VIEW_Print_topslot_' + side))
                        cut += 1
                info['top_slots'] = cut
            if ps.pads:                      # a pocket = the recess cut deeper by the pad depth, only inside each pad circle
                ctrl = bpy.data.objects['VIEW_FIT_CONTROL']
                deep = link(cutter.copy())
                deep.hide_viewport = False
                deep.driver_remove('modifiers["Padding gap offset"].strength')
                deep.modifiers['Padding gap offset'].strength = (float(ctrl['Clearance_mm']) + ps.pad_depth) / 1000.0
                context.view_layer.update()
                context.evaluated_depsgraph_get().update()
                frozen = static_copy('tmp_print_deep', deep)
                r = ps.pad_size / 2000.0
                for i in range(3):
                    pocket = shared('tmp_print_pocket', frozen)
                    boolean(pocket, 'INTERSECT', visible_helper('VIEW_Print_pad_%d' % i, scale=(r, 0.25, r)))
                    for ob in obs:
                        boolean(ob, 'DIFFERENCE', pocket)

        def drill_mesh():                    # a round bar 1 long and 1 in radius, for drain holes
            import bmesh
            me = bpy.data.meshes.new('tmp_print_drill')
            bm = bmesh.new()
            bmesh.ops.create_cone(bm, cap_ends=True, segments=24, radius1=1.0, radius2=1.0, depth=1.0)
            bm.to_mesh(me)
            bm.free()
            temp_meshes.append(me)
            return me

        def boolean(ob, op, other):
            mod = ob.modifiers.new('print %d' % len(ob.modifiers), 'BOOLEAN')
            mod.operation = op
            mod.object = other
            mod.solver = solver

        def arrays(ob):
            context.view_layer.update()
            dg = context.evaluated_depsgraph_get()
            dg.update()
            return world_arrays(ob, dg)

        own = custom_model()
        if own is not None:                  # the user's own model: one part, nothing to join
            info.update({'custom': True, 'join': False, 'overlap_cm3': 0.0, 'model_file': own.get('source_file', '')})
            context.evaluated_depsgraph_get().update()
            ob = static_copy('tmp_print_hand', own)
            if ps.nostril_gap >= 0.05:
                boolean(ob, 'DIFFERENCE', visible_helper('VIEW_Print_vent'))
            if ps.strap:
                for side in ('Left', 'Right'):
                    if not bpy.data.objects[strap_helper(side)].hide_viewport:
                        boolean(ob, 'DIFFERENCE', visible_helper(strap_helper(side)))
            extras({'Left': ob, 'Right': ob})
            finals = [('Model', 'mask_custom', ob)]
        else:
            if ps.join:                          # the lean must come before the recess, so copy the hands without it
                set_bool(False)
                context.view_layer.update()
            context.evaluated_depsgraph_get().update()
            side_obj = {('Left' if 'Left' in h.name else 'Right'): static_copy('tmp_print_hand', h) for h in hands()}
            if ps.join:
                set_bool(True)
                context.view_layer.update()
            base = {side: shared('tmp_print_base', ob) for side, ob in side_obj.items()}

            # do the two hands run into each other?
            probe = shared('tmp_print_probe', side_obj['Left'])
            boolean(probe, 'INTERSECT', base['Right'])
            co, tri = arrays(probe)
            overlap = 0.0
            if len(tri):
                v = co[tri]
                overlap = abs(float(np.einsum('ij,ij->i', v[:, 0], np.cross(v[:, 1], v[:, 2])).sum() / 6.0)) * 1e6
            info['overlap_cm3'] = overlap

            if ps.join:
                def smooth(x):
                    x = np.clip(x, 0.0, 1.0)
                    return x * x * (3 - 2 * x)
                local = {}
                for side, ob in side_obj.items():
                    co = np.empty(len(ob.data.vertices) * 3)
                    ob.data.vertices.foreach_get('co', co)
                    local[side] = co.reshape(-1, 3)
                found = join_point(local)
                if found is None:
                    raise ValueError('The index fingertips could not be found, so the hands cannot be joined.')
                lean = found[1] / 2.0 + ps.join_overlap / 1000.0
                info['lean_mm'] = lean * 1000.0
                info['finger_gap_mm'] = found[1] * 1000.0
                thumbs = {s: c[(np.abs(c[:, 0]) < 0.012) & (c[:, 2] < 1.56)] for s, c in local.items()}
                thumb_gap = 1.0
                if len(thumbs['Left']) and len(thumbs['Right']):
                    b = thumbs['Right'][::max(1, len(thumbs['Right']) // 4000)]
                    for start in range(0, len(thumbs['Left']), 400):
                        chunk = thumbs['Left'][start:start + 400]
                        thumb_gap = min(thumb_gap, float(np.linalg.norm(chunk[:, None, :] - b[None, :, :], axis=2).min()))
                info['thumbs_fused'] = bool(thumb_gap < THUMB_TOUCH)
                z_join = float(found[0][2])
                for side, ob in side_obj.items():
                    sgn = 1.0 if side == 'Left' else -1.0
                    co = local[side]
                    shift = lean * smooth((co[:, 2] - (z_join - SKEW_REACH)) / SKEW_REACH)       # fingers: grows with height
                    if info['thumbs_fused']:                                                       # thumbs: grows toward the tips
                        shift = shift + (ps.join_overlap / 1000.0) * smooth((0.045 - np.abs(co[:, 0])) / 0.045) * smooth((1.56 - co[:, 2]) / 0.02)
                    co[:, 0] -= sgn * shift
                    ob.data.vertices.foreach_set('co', co.ravel())
                    ob.data.update()
                    boolean(ob, 'DIFFERENCE', cutter)        # the face recess, cut after the lean so it stays exact
            if ps.nostril_gap >= 0.05:
                vent = visible_helper('VIEW_Print_vent')
                for ob in side_obj.values():
                    boolean(ob, 'DIFFERENCE', vent)
            if ps.strap:
                for side, ob in side_obj.items():
                    boolean(ob, 'DIFFERENCE', visible_helper(strap_helper(side)))
            extras(side_obj)
            if ps.join:
                mask = side_obj['Left']
                boolean(mask, 'UNION', side_obj['Right'])    # the overlapping fingertips fuse; nothing is added
                if ps.brace and not bpy.data.objects['VIEW_Print_brace'].hide_viewport:
                    boolean(mask, 'UNION', visible_helper('VIEW_Print_brace'))   # the optional bridge: this does add material
                    boolean(mask, 'DIFFERENCE', cutter)                          # and the face recess is kept clear of it
                    info['brace'] = True
                finals = [('Mask', 'mask_joined', mask)]
            else:
                if overlap > OVERLAP_LIMIT_CM3:              # separate parts must not occupy the same space: the right hand gives way
                    boolean(side_obj['Right'], 'DIFFERENCE', base['Left'])
                    info['overlap_trimmed'] = True
                finals = [('Left', 'hand_left', side_obj['Left']), ('Right', 'hand_right', side_obj['Right'])]

        for label, stem, ob in finals:
            co, tri = arrays(ob)
            solid_cm3 = None
            if ps.shell and len(tri):
                kept, facts = analyse_solid(co, tri)
                solid_cm3 = facts['volume_cm3']
                wall = ps.shell_wall / 1000.0
                me = mesh_from_arrays('tmp_print_solid', co, kept)
                temp_meshes.append(me)
                solid = link(bpy.data.objects.new('tmp_print_solid', me))
                vol_data = bpy.data.volumes.new('tmp_print_volume')
                temp_volumes.append(vol_data)
                vol = link(bpy.data.objects.new('tmp_print_volume', vol_data))
                m2v = vol.modifiers.new('fog', 'MESH_TO_VOLUME')     # density ramps from 0 at the surface to 1 at 2 x wall deep
                m2v.object = solid
                m2v.resolution_mode = 'VOXEL_SIZE'
                m2v.voxel_size = SHELL_VOXEL
                m2v.interior_band_width = 2.0 * wall
                m2v.density = 1.0
                cme = bpy.data.meshes.new('tmp_print_cavity')
                temp_meshes.append(cme)
                cavity = link(bpy.data.objects.new('tmp_print_cavity', cme))
                v2m = cavity.modifiers.new('surface', 'VOLUME_TO_MESH')  # the surface at half density is exactly one wall deep
                v2m.object = vol
                v2m.resolution_mode = 'VOXEL_SIZE'
                v2m.voxel_size = SHELL_VOXEL
                v2m.threshold = 0.5
                v2m.adaptivity = 0.0
                skin = shared('tmp_print_skin', solid)
                boolean(skin, 'DIFFERENCE', cavity)
                if ps.drain:                 # one hole at the lowest point of the hollow and one at the highest, out through the face side
                    cco, _ctri = arrays(cavity)
                    if len(cco):
                        r = ps.drain_size / 2000.0
                        for point, dz in ((cco[cco[:, 2].argmin()], 1.0), (cco[cco[:, 2].argmax()], -1.0)):
                            drill = link(bpy.data.objects.new('tmp_print_drill', drill_mesh()))
                            drill.matrix_world = Matrix.LocRotScale((float(point[0]), float(point[1]) + 0.15 - 2.0 * r, float(point[2]) + dz * (r + 0.0005)),
                                                                    Euler((math.radians(90.0), 0.0, 0.0)), (r, r, 0.30))
                            boolean(skin, 'DIFFERENCE', drill)
                        info['drain_holes'] = info.get('drain_holes', 0) + 2
                co, tri = arrays(skin)
                stem += '_shelled'
            parts.append([label, stem, co, tri, solid_cm3])
    finally:
        for ob in temp:
            bpy.data.objects.remove(ob)
        for me in temp_meshes:
            if me.users == 0:
                bpy.data.meshes.remove(me)
        for vd in temp_volumes:
            if vd.users == 0:
                bpy.data.volumes.remove(vd)
        restore_state(context, before)
    return parts, info


def check_walls(context, with_parts=False):
    """Builds the print parts, checks them, redraws the red markers and the print result, and stores the facts.

    Returns the result, or (result, [(label, file stem, vertices, kept triangles)]) when with_parts is set.
    """
    import numpy as np
    scene = bpy.data.scenes[SCENE]
    parts, info = build_print_parts(context)
    result = {'signature': print_signature(), 'limits': list(THIN_LIMITS_MM), 'hands': {}, 'info': info}
    pts, nrms, trees, out = [], [], [], []
    for label, stem, co, tri, solid_cm3 in parts:
        if len(tri) == 0:
            raise ValueError('%s came out empty. Turn the print options off one at a time to find the cause.' % label)
        kept, facts = analyse_solid(co, tri)
        areas, p, nrm, tree = wall_thickness(co, kept)
        facts['thin_cm2'] = [areas[lim] for lim in THIN_LIMITS_MM]
        facts['file'] = stem + '.stl'
        if solid_cm3 is not None:
            facts['solid_cm3'] = solid_cm3
        result['hands'][label] = facts
        pts.append(p)
        nrms.append(nrm)
        trees.append(tree)
        out.append((label, stem, co, kept))
    ps = print_settings()
    info['sight'] = sight_check(trees, ps.eye_spacing)
    info.update(weight_and_balance(out, result['hands'], ps))
    bx, by, bz = bed_size(ps)
    info['bed'] = [BEDS[ps.bed][0] if ps.bed != 'CUSTOM' else 'your printer', bx, by, bz]
    for label, f in result['hands'].items():
        dims = {'AS_POSED': (f['width_mm'], f['depth_mm'], f['height_mm']), 'BACK_DOWN': (f['width_mm'], f['height_mm'], f['depth_mm']),
                'FRONT_DOWN': (f['width_mm'], f['height_mm'], f['depth_mm'])}[ps.orient]
        f['bed_fit'] = bed_fit(dims, (bx, by, bz))
    guides = guide_objects()
    if 'NOSE_TIP' in guides:
        base = guides['NOSE_TIP'].matrix_world.translation + Vector(NOSTRIL_OFFSET)
        dists = [tree.find_nearest(base + Vector((dx, 0.0, 0.0)))[3] for tree in trees for dx in (-0.009, 0.009)]
        info['nostril_clear_mm'] = min(dists) * 1000.0
    show_thin_points(context, np.concatenate(pts), np.concatenate(nrms))
    for o in [o for o in bpy.data.objects if o.name.startswith(RESULT_PREFIX)]:
        data = o.data
        bpy.data.objects.remove(o)
        if data and data.users == 0:
            bpy.data.meshes.remove(data)
    coll = bpy.data.collections.get('VIEW_Model') or context.scene.collection
    mat = bpy.data.materials.get('VIEW_Hand_material')
    for label, stem, co, kept in out:
        me = mesh_from_arrays(RESULT_PREFIX + '_' + label + '_mesh', co, kept)
        if mat:
            me.materials.append(mat)
        ob = bpy.data.objects.new(RESULT_PREFIX + '_' + label, me)
        ob.hide_select = True
        ob['note'] = 'The part as it was last checked or exported. Rebuilt by Check for printing.'
        coll.objects.link(ob)
    scene['print_check_json'] = json.dumps(result)
    update_print_helpers(context)
    return (result, out) if with_parts else result


def bed_size(ps):
    if ps.bed == 'CUSTOM':
        return float(ps.bed_x), float(ps.bed_y), float(ps.bed_z)
    return tuple(float(v) for v in BEDS[ps.bed][1:])


def bed_fit(dims, bed):
    """'fits' as exported, 'turn' if it only fits another way up, or 'big' if it fits no way up (sizes in mm)."""
    from itertools import permutations
    x, y, z = dims
    if z <= bed[2] and ((x <= bed[0] and y <= bed[1]) or (x <= bed[1] and y <= bed[0])):
        return 'fits'
    for a, b, c in permutations(dims):
        if c <= bed[2] and ((a <= bed[0] and b <= bed[1]) or (a <= bed[1] and b <= bed[0])):
            return 'turn'
    return 'big'


def sight_check(trees, spacing_mm):
    """What each eye can see past the parts. Rays leave each eye in every direction within SIGHT_CONE_DEG of
    straight ahead; the result gives the share that get past, and whether the view straight ahead is clear."""
    import numpy as np
    head, (lo, hi) = _head_tree()
    eye_z, _y = eye_line()
    dirs, central = [], []
    steps = np.radians(np.linspace(-SIGHT_CONE_DEG, SIGHT_CONE_DEG, 21))
    for a in steps:
        for b in steps:
            if a * a + b * b <= math.radians(SIGHT_CONE_DEG) ** 2 + 1e-9:
                dirs.append(Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b))))
                central.append(a * a + b * b <= math.radians(3.0) ** 2 + 1e-9)
    out = {}
    for side, sgn in (('Left', 1.0), ('Right', -1.0)):
        hit = head.ray_cast(Vector((sgn * spacing_mm / 2000.0, float(lo[1]) - 0.1, eye_z)), Vector((0.0, 1.0, 0.0)))
        if hit[0] is None:
            continue
        eye = hit[0] + Vector((0.0, -0.0005, 0.0))
        clear = [not any(tree.ray_cast(eye, d)[0] is not None for tree in trees) for d in dirs]
        out[side] = {'clear_pct': 100.0 * sum(clear) / len(clear), 'ahead': all(c for c, mid in zip(clear, central) if mid)}
    return out


def weight_and_balance(parts, facts, ps):
    """Estimated printed weight and where the centre of mass sits. A rule of thumb, not a measurement."""
    import numpy as np
    mass, moment, vol_sum = 0.0, np.zeros(3), 0.0
    for label, _stem, co, kept in parts:
        f = facts[label]
        v = co[kept]
        signed = np.einsum('ij,ij->i', v[:, 0], np.cross(v[:, 1], v[:, 2])) / 6.0
        moment += (signed[:, None] * v.sum(1) / 4.0).sum(0)
        vol_sum += signed.sum()
        if 'solid_cm3' in f:                 # hollow shell: all of it is material
            grams = f['volume_cm3'] * PLA_G_CM3
        else:
            skin = min(f['volume_cm3'], f['area_cm2'] * SHELL_SKIN_CM)
            grams = (skin + (f['volume_cm3'] - skin) * ps.infill / 100.0) * PLA_G_CM3
        f['mass_g'] = grams
        mass += grams
    out = {'mass_g': mass, 'infill': float(ps.infill), 'balance': []}
    if abs(vol_sum) < 1e-12:
        return out
    com = moment / vol_sum
    guides = guide_objects()
    eye_z, _y = eye_line(guides)
    brow_y = guides['BROW'].matrix_world.translation.y if 'BROW' in guides else -0.144
    forward = (brow_y - com[1]) * 1000.0                     # how far the centre of mass sits in front of the brow
    below = (eye_z + ps.strap_height / 1000.0 - com[2]) * 1000.0   # and how far below the side straps
    out['com_mm'] = [float(com[0]) * 1000.0, float(forward), float(below)]
    if abs(com[0]) * 1000.0 > 10.0:
        out['balance'].append('Lopsided: %.0f mm to the %s' % (abs(com[0]) * 1000.0, 'left' if com[0] > 0 else 'right'))
    if mass > 150.0 and forward > 45.0 and not ps.strap_top:
        out['balance'].append('Front-heavy: add a top strap')
    if mass > 400.0:
        out['balance'].append('Heavy: %.0f g. Lower the infill' % mass)
    return out


def stored_check():
    scene = bpy.data.scenes.get(SCENE)
    try:
        return json.loads(scene['print_check_json'])
    except Exception:
        return None


def export_folder():
    base = os.path.dirname(bpy.data.filepath)
    if not base:
        raise ValueError('Save the file first, so the export has a folder to go in.')
    folder = os.path.join(base, EXPORT_DIR, time.strftime('%Y-%m-%d_%H%M%S'))
    os.makedirs(folder, exist_ok=True)
    return folder


def export_for_printing(context):
    """Writes the print parts as STL in millimetres with a report. Returns (folder, result, warnings)."""
    import numpy as np
    folder = export_folder()
    result, parts = check_walls(context, with_parts=True)   # also refreshes the red markers and the stored check
    info = result['info']
    ps = print_settings()
    written = []
    for label, stem, co, kept in parts:
        written += write_part(folder, stem, co, kept)
    how = {'AS_POSED': 'as posed in the viewer: Z up, wearer\'s left = +X', 'BACK_DOWN': 'lying down, the side that faces the wearer on the bed',
           'FRONT_DOWN': 'lying down, the front of the mask on the bed'}[ps.orient]
    lines = ['Hand mask face fit %s - print export' % VERSION, time.strftime('%d %B %Y %H:%M'), '',
             'Files (millimetres, 1:1, %s; each sits on Z = 0, centred):' % how]
    lines += ['  %-28s print this' % name for name in written]
    if len(parts) == 2:
        offset = len(parts[0][2])
        write_stl(os.path.join(folder, 'both_hands_reference.stl'), np.concatenate([parts[0][2], parts[1][2]]),
                  np.concatenate([parts[0][3], parts[1][3] + offset]))
        lines.append('  %-28s both hands in position, for reference only' % 'both_hands_reference.stl')
    lines += ['', 'Settings']
    sig = result['signature']
    for key, label in (('Wrap_mm', 'Wrap'), ('Nest_mm', 'Toward face'), ('Clearance_mm', 'Face / padding gap'),
                       ('Cut_smooth_mm', 'Cut smoothing'), ('Wrist_trim_mm', 'Wrist trim')):
        lines.append('  %-20s %6.1f mm' % (label, sig.get(key, 0.0)))
    if info.get('custom'):
        ms = model_settings()
        lines += ['', 'Your own model replaces the hands (Wrap, Toward face and Wrist trim above do not apply)',
                  '  File                 %s' % info.get('model_file', ''),
                  '  Size (longest side)  %6.1f mm' % ms.size,
                  '  Left / right         %6.1f mm' % ms.side,
                  '  Up / down            %6.1f mm from the middle of the face' % ms.height,
                  '  Into the face        %6.1f mm past first contact' % ms.toward,
                  '  Tilt / roll / turn   %.0f / %.0f / %.0f degrees' % (ms.tilt, ms.roll, ms.turn)]
    lines += ['', 'Print options',
              '  Join at index fingers  %s' % (('yes: fingers leaned in %.1f mm at the tips, overlapping %.1f mm; thumbs %s'
                                                % (info.get('lean_mm', 0.0), sig.get('join_overlap', 0.0), 'pressed together too' if info.get('thumbs_fused') else 'not touching, left alone'))
                                               if info['join'] else 'no'),
              '  Side strap             %s' % (('%s, %s, %.0f mm above the eye line, %.0f mm in from the edge'
                                                % (('%.1f mm cord holes' % sig.get('cord_hole', 1.5)) if sig.get('strap_style') == 'CORD'
                                                   else '%.0f x %.0f mm slots' % (SLOT_MM[0], SLOT_MM[1]),
                                                   'right through' if sig.get('strap_depth', 0.0) < 0.05 else '%.0f mm deep from the back' % sig.get('strap_depth', 0.0),
                                                   sig.get('strap_height', 0.0), sig.get('strap_inset', 0.0))) if info['strap'] else 'no'),
              '  Nostril gap            %s' % ('%.1f mm' % info['nostril_gap_mm'] if info['nostril_gap_mm'] >= 0.05 else 'none'),
              '  Shell                  %s' % ('yes, %.1f mm wall%s' % (info['shell_wall_mm'], ', %d drain holes of %.0f mm' % (info['drain_holes'], ps.drain_size)
                                                                         if info.get('drain_holes') else '') if info['shell'] else 'no, solid'),
              '  Eye openings           %s' % ('yes, each %.0f wide x %.0f high mm, centres %.0f mm apart, %.0f mm above the eye line'
                                               % (ps.eye_width, ps.eye_height, ps.eye_spacing, ps.eye_up) if ps.eye else 'no'),
              '  Top strap slots        %s' % ('yes, %d cut, %.0f mm from the centre line, %.0f mm below the top edge'
                                               % (info.get('top_slots', 0), ps.strap_top_x, ps.strap_top_inset) if ps.strap_top else 'no'),
              '  Bridge at the join     %s' % ('yes, %.0f mm, added material' % ps.brace_size if info.get('brace') else 'no'),
              '  Padding pockets        %s' % ('yes, %.0f mm across, %.1f mm deep' % (ps.pad_size, ps.pad_depth) if ps.pads else 'no'),
              '', 'Checks',
              '  Hands overlapping each other   %s%s' % ('not applicable' if info.get('custom') else '%.2f cm3' % info.get('overlap_cm3', 0.0),
                                                              '  (removed from the right hand so the parts fit together)' if info['overlap_trimmed'] else ''),
              '  Nearest part to the nostrils   %.1f mm' % info.get('nostril_clear_mm', float('nan'))]
    if ps.pads:
        cx, cz = face_centre()
        lines += ['', 'Padding pocket centres (mm from the centre line, mm above the middle of the face)']
        for name, (x, _y, z) in zip(('Forehead', 'Left cheek', 'Right cheek'), pad_spots(ps, guide_objects())):
            lines.append('  %-14s %6.1f  %6.1f' % (name, (x - cx) * 1000.0, (z - cz) * 1000.0))
    lines += ['', 'Sight (share of everything within %.0f degrees of straight ahead that each eye can see past the mask)' % SIGHT_CONE_DEG]
    for side, s in info.get('sight', {}).items():
        lines.append('  %-6s eye   %3.0f%%   straight ahead: %s' % (side, s['clear_pct'], 'clear' if s['ahead'] else 'BLOCKED'))
    lines += ['', 'Weight and balance (estimates)',
              '  About %.0f g in PLA at %.0f%% infill' % (info.get('mass_g', 0.0), info.get('infill', 0.0))]
    if 'com_mm' in info:
        cx, fwd, low = info['com_mm']
        lines.append('  Centre of mass: %.0f mm off the centre line, %.0f mm %s the brow, %.0f mm %s the side straps'
                     % (abs(cx), abs(fwd), 'in front of' if fwd > 0 else 'behind', abs(low), 'below' if low > 0 else 'above'))
    lines += ['  ' + w for w in info.get('balance', [])]
    bed = info.get('bed')
    if bed:
        lines += ['', 'Printer bed: %s, %.0f x %.0f x %.0f mm' % tuple(bed)]
        for label, f in result['hands'].items():
            lines.append('  %-10s %s' % (label, {'fits': 'fits as exported', 'turn': 'fits only if turned another way up', 'big': 'DOES NOT FIT any way up'}[f['bed_fit']]))
    lines += ['', 'Measurements the head was built from (mm)']
    for key, label, _a, _b, _axis, _lim in MEASURES:
        lines.append('  %-20s %6.1f' % (label, sig.get(key, float('nan'))))
    warnings = []
    for label, f in result['hands'].items():
        name = 'Joined mask' if label == 'Mask' else 'Your model' if label == 'Model' else label + ' hand'
        lines += ['', '%s  (%s)' % (name, f['file']),
                  '  Size            %.1f wide x %.1f high x %.1f deep mm' % (f['width_mm'], f['height_mm'], f['depth_mm'])]
        if 'solid_cm3' in f:
            lines += ['  Volume          %.1f cm3 of material in the shell  (%.1f cm3 before hollowing; about %.0f g in PLA)'
                      % (f['volume_cm3'], f['solid_cm3'], f['volume_cm3'] * 1.24),
                      '  Hollow spaces   %d, sealed' % f['cavities']]
        else:
            lines.append('  Volume          %.1f cm3  (about %.0f g in PLA if printed solid; far less with infill)' % (f['volume_cm3'], f['volume_cm3'] * 1.24))
        lines += ['  Triangles       %d' % f['triangles'],
                  '  Watertight      %s' % ('yes' if f['open_edges'] == 0 else 'NO - %d open edges' % f['open_edges']),
                  '  Pinched edges   %d  (tiny spots where the surface touches itself; watertight, slicers cope)' % f['pinched_edges'],
                  '  Separate pieces %d' % f['pieces_kept'],
                  '  Left out        %d loose piece(s) under %.1f cm3, %.2f cm3 in total' % (f['pieces_dropped'], SMALL_PIECE_CM3, f['dropped_cm3'])]
        for lim, area in zip(result['limits'], f['thin_cm2']):
            lines.append('  Wall under %.1f mm  %.1f cm2  (%.1f%% of the surface)' % (lim, area, 100.0 * area / f['area_cm2']))
        if f['open_edges']:
            warnings.append('%s has holes in its surface. Do not print it; change a slider slightly and export again.' % name)
        if f['pieces_kept'] > 1 and label == 'Mask':
            warnings.append('The join did not connect the hands: the mask is in %d pieces. Raise Join overlap.' % f['pieces_kept'])
        elif f['pieces_kept'] > 1:
            warnings.append('%s is in %d separate pieces. The recess or a print option has cut it apart.' % (name, f['pieces_kept']))
    for label, f in result['hands'].items():
        if f.get('bed_fit') == 'big':
            warnings.append('%s is too big for the printer bed any way up. %s' % (
                'Your model' if label == 'Model' else 'The joined mask' if label == 'Mask' else label + ' hand',
                'Untick Join at index fingers to print the hands separately, or cut it in your slicer (PrusaSlicer: Cut tool, key C, which can add pegs).'
                if label == 'Mask' else 'Cut it in your slicer (PrusaSlicer: Cut tool, key C, which can add pegs).'))
        elif f.get('bed_fit') == 'turn':
            warnings.append('%s fits the printer bed only if turned another way up in the slicer.' % ('Your model' if label == 'Model' else 'The joined mask' if label == 'Mask' else label + ' hand'))
    if info.get('sight') and not any(s['ahead'] for s in info['sight'].values()):
        warnings.append('Neither eye can see straight ahead through the mask. Turn on Eye openings, or move the mask.')
    warnings += info.get('balance', [])
    if info.get('nostril_clear_mm', 99.0) < NOSTRIL_WARN_MM:
        warnings.append('The mask comes within %.1f mm of the nostrils. Raise Nostril gap so the wearer can breathe freely.' % info['nostril_clear_mm'])
    lines += ['', 'Notes',
              '  The recess always tapers to a thin edge where it meets the outside of the part. A slicer drops',
              '  anything thinner than the nozzle width, so expect that edge to print slightly short.',
              '  Red markers in the viewer show where the wall is under %.1f mm.' % THIN_LIMITS_MM[1]]
    if info['shell']:
        lines += ['  The shelled part has sealed hollow spaces. For resin printing add drain holes in your slicer.',
                  '  For filament printing a solid part with low infill is usually the easier way to save weight.']
    if info['join']:
        lines += ['  The joined mask is one wide part, held together where the index fingertips overlap%s.' % (' and at the thumbs' if info.get('thumbs_fused') else ''),
                  '  Handle it gently and check it fits your printer before slicing.']
    lines += ['', 'Warnings'] + (['  ' + w for w in warnings] if warnings else ['  none'])
    with open(os.path.join(folder, 'report.txt'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(lines) + '\n')
    scene = bpy.data.scenes[SCENE]
    scene['last_export'] = folder
    return folder, result, warnings


def export_fit_test(context, thickness_mm=FIT_SHELL_MM, contact_only=None, margin_mm=None):
    """Writes a thin shell of the recess surface over the area the hands cover, for a test print.

    The inside of the shell is the model's face surface itself, with no padding gap, so the printed shell
    should touch the real face evenly. Cut smoothing still applies. Returns (path, facts).

    The shell is always cut open around both eyes. The model head has hollow eye sockets, so without this the
    shell lines the inside of them and bulges back toward the wearer's eyes.

    contact_only keeps just the part of the shell where the mask rests on the face (the footprint of the
    recess: where the hands come within the padding gap of the face) plus margin_mm around it. Both default
    to the sidebar settings.
    """
    import numpy as np
    ps = print_settings()
    if contact_only is None:
        contact_only = bool(ps.fit_contact) if ps is not None else False
    if margin_mm is None:
        margin_mm = float(ps.fit_margin) if ps is not None else 8.0
    cutter = bpy.data.objects['VIEW_Face_Cutter']
    folder = export_folder()
    before = print_state(context)
    temp = []
    try:
        dg = context.evaluated_depsgraph_get()
        dg.update()
        lo = [1e9] * 3
        hi = [-1e9] * 3
        for ob in mask_parts():
            ev = ob.evaluated_get(dg)
            for corner in ev.bound_box:
                p = ev.matrix_world @ Vector(corner)
                for i in range(3):
                    lo[i] = min(lo[i], p[i])
                    hi[i] = max(hi[i], p[i])
        gap = 0.0   # the test piece must touch the face, so the padding gap is left out
        keep = None
        if contact_only:
            # the hands as sculpted (no recess), grown by the padding gap plus the margin: the shell inside
            # that region is where the mask rests on the face, with a border of margin_mm
            set_bool(False)
            context.view_layer.update()
            dg = context.evaluated_depsgraph_get()
            dg.update()
            cos, tris, n = [], [], 0
            for ob in mask_parts():
                hco, htri = world_arrays(ob, dg)
                cos.append(hco)
                tris.append(htri + n)
                n += len(hco)
            ctrl = bpy.data.objects.get('VIEW_FIT_CONTROL')
            grow = (float(ctrl['Clearance_mm']) if ctrl and 'Clearance_mm' in ctrl else 0.0) / 1000.0 + margin_mm / 1000.0
            keep = bpy.data.objects.new('tmp_fit_keep', mesh_from_arrays('tmp_fit_keep', np.vstack(cos), np.vstack(tris)))
            context.scene.collection.objects.link(keep)
            temp.append(keep)
            m = keep.modifiers.new('rebuild', 'REMESH')
            m.mode, m.voxel_size = 'VOXEL', FIT_KEEP_VOXEL
            m = keep.modifiers.new('grow', 'DISPLACE')
            m.direction, m.mid_level, m.strength = 'NORMAL', 0.0, grow
            m = keep.modifiers.new('clean', 'REMESH')
            m.mode, m.voxel_size = 'VOXEL', FIT_KEEP_VOXEL
            set_bool(True)

        def variant(extra):
            ob = cutter.copy()
            context.scene.collection.objects.link(ob)
            ob.hide_viewport = False
            ob.driver_remove('modifiers["Padding gap offset"].strength')
            ob.modifiers['Padding gap offset'].strength = gap + extra
            temp.append(ob)
            return ob
        outer, inner = variant(thickness_mm / 1000.0), variant(0.0)
        me = bpy.data.meshes.new('tmp_fit_box')
        x0, x1, y0, y1, z0, z1 = lo[0], hi[0], lo[1] - 0.05, hi[1], lo[2], hi[2]
        me.from_pydata([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], [],
                       [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
        box = bpy.data.objects.new('tmp_fit_box', me)
        context.scene.collection.objects.link(box)
        temp.append(box)
        solver = mask_parts()[0].modifiers[BOOL].solver
        steps = [('minus face', 'DIFFERENCE', inner), ('clip', 'INTERSECT', box)]
        if keep is not None:
            steps.append(('contact only', 'INTERSECT', keep))
        import bmesh
        eye_z, eye_y = eye_line()
        spacing = (float(ps.eye_spacing) if ps is not None else 64.0) / 2000.0
        for sgn in (1.0, -1.0):
            eme = bpy.data.meshes.new('tmp_fit_eye')
            bm = bmesh.new()
            bmesh.ops.create_icosphere(bm, subdivisions=4, radius=1.0)
            bm.to_mesh(eme)
            bm.free()
            eye = bpy.data.objects.new('tmp_fit_eye', eme)
            eye.location = (sgn * spacing, eye_y, eye_z)
            eye.scale = (FIT_EYE_HALF[0], 0.25, FIT_EYE_HALF[1])
            context.scene.collection.objects.link(eye)
            temp.append(eye)
            steps.append(('eye opening', 'DIFFERENCE', eye))
        for name, op, other in steps:
            mod = outer.modifiers.new(name, 'BOOLEAN')
            mod.operation = op
            mod.object = other
            mod.solver = solver
        context.view_layer.update()
        dg = context.evaluated_depsgraph_get()
        dg.update()
        co, tri = world_arrays(outer, dg)
    finally:
        for ob in temp:
            data = ob.data if ob.name.startswith('tmp_fit') else None
            bpy.data.objects.remove(ob)
            if data:
                bpy.data.meshes.remove(data)
        restore_state(context, before)
    if len(tri) == 0:
        raise ValueError('The fit-test shell came out empty. Check that the hands sit over the face.')
    kept, facts = analyse_solid(co, tri)
    facts['contact_only'], facts['margin_mm'] = bool(contact_only), float(margin_mm)
    names = write_part(folder, 'fit_test_shell', co, kept)
    path = os.path.join(folder, names[0])
    with open(os.path.join(folder, 'report.txt'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join([
            'Hand mask face fit %s - fit-test shell' % VERSION, time.strftime('%d %B %Y %H:%M'), '',
            'fit_test_shell.stl (millimetres, 1:1): a %.1f mm shell over the part of the face the hands cover.' % thickness_mm,
            'Its inside surface is the model face itself, with no padding gap, so it should touch the real face.',
            'Print it, hold it to the face, and see whether it sits evenly. If it rocks or gaps, re-check the measurements.',
            'It is cut open around both eyes. Keep your eyes closed while you bring it to your face.', '',
            ('Coverage        contact areas only, with a %.0f mm margin around them' % margin_mm) if contact_only
            else 'Coverage        everything the hands cover',
            'Size            %.1f wide x %.1f high x %.1f deep mm' % (facts['width_mm'], facts['height_mm'], facts['depth_mm']),
            'Volume          %.1f cm3' % facts['volume_cm3'],
            'Watertight      %s' % ('yes' if facts['open_edges'] == 0 else 'NO - %d open edges' % facts['open_edges']),
            'Pinched edges   %d' % facts['pinched_edges'],
            'Separate pieces %d%s' % (facts['pieces_kept'], '' if facts['pieces_kept'] == 1 else
                                      '  (the contact areas are not connected: raise the margin for one piece)')]) + '\n')
    bpy.data.scenes[SCENE]['last_export'] = folder
    bpy.data.scenes[SCENE]['last_fit_test'] = json.dumps({k: facts[k] for k in ('volume_cm3', 'pieces_kept', 'width_mm', 'height_mm', 'contact_only', 'margin_mm')})
    return path, facts


CARD_MM = 3.0                          # thickness of each profile card
CARD_RIM_MM = 14.0                     # how far each card stands out from the face
CARD_GAP_MM = 10.0                     # space between the cards on the print plate
CARD_BROW_UP_MM = 10.0                 # the brow card sits this far above the brow line
CARD_CHEEK_DOWN_MM = 24.0              # the cheek card sits this far below the eye line


def export_profile_cards(context):
    """Writes three flat cards, each the outline of the model face along one line, for a quick fit check.

    Card 1 (one notch) runs down the centre line from the forehead to the nose tip; card 2 (two notches) runs
    across the brow, CARD_BROW_UP_MM above the brow line; card 3 (three notches) across the cheeks,
    CARD_CHEEK_DOWN_MM below the eye line. The inside edge of each card is the face surface with no padding gap,
    so it should touch the real face evenly. They lie flat on one plate. Returns (path, facts).
    """
    import numpy as np
    cutter = bpy.data.objects['VIEW_Face_Cutter']
    folder = export_folder()
    before = print_state(context)
    temp = []
    T, RIM = CARD_MM / 1000.0, CARD_RIM_MM / 1000.0
    try:
        def variant(extra, voxel=None):
            ob = cutter.copy()
            context.scene.collection.objects.link(ob)
            ob.hide_viewport = False
            ob.driver_remove('modifiers["Padding gap offset"].strength')
            ob.modifiers['Padding gap offset'].strength = extra
            if voxel:
                m = ob.modifiers.new('clean', 'REMESH')
                m.mode, m.voxel_size = 'VOXEL', voxel
            temp.append(ob)
            return ob

        def solid(name, lo_, hi_):
            ob = bpy.data.objects.new('tmp_card_' + name, box_mesh('tmp_card_' + name, lo_, hi_))
            context.scene.collection.objects.link(ob)
            temp.append(ob)
            return ob

        inner, outer = variant(0.0), variant(RIM, 0.001)
        solver = mask_parts()[0].modifiers[BOOL].solver
        head, (lo, hi) = _head_tree()
        guides = guide_objects()
        eye_z, _y = eye_line(guides)
        tip = nose_guide()
        brow_z = guides['BROW'].matrix_world.translation.z if 'BROW' in guides else eye_z + 0.02
        model = model_measurements()

        def face_y(x, z):
            hit = head.ray_cast(Vector((x, float(lo[1]) - 0.2, z)), Vector((0.0, 1.0, 0.0)))
            if hit[0] is None:
                raise ValueError('The face could not be found at %.0f mm across, %.0f mm above the eye line.' % (x * 1000, (z - eye_z) * 1000))
            return hit[0].y

        def notches(n, x, z, across):
            y0 = face_y(x, z) - RIM
            out = []
            for k in range(n):
                o = (k - (n - 1) / 2.0) * 0.008
                if across:
                    out.append(solid('notch', (x + o - 0.002, y0 - 0.02, z - 0.01), (x + o + 0.002, y0 + 0.004, z + 0.01)))
                else:
                    out.append(solid('notch', (x - 0.01, y0 - 0.02, z + o - 0.002), (x + 0.01, y0 + 0.004, z + o + 0.002)))
            return out

        def card(name, lo_, hi_, cuts):
            ob = solid(name, lo_, hi_)
            for op, other in [('INTERSECT', outer), ('DIFFERENCE', inner)] + [('DIFFERENCE', c) for c in cuts]:
                m = ob.modifiers.new(op, 'BOOLEAN')
                m.operation, m.object, m.solver = op, other, solver
            context.view_layer.update()
            dg = context.evaluated_depsgraph_get()
            dg.update()
            co, tri = world_arrays(ob, dg)
            if len(tri) == 0:
                raise ValueError('The %s card came out empty. Check that the head is in place.' % name)
            kept, f = analyse_solid(co, tri)
            return co, kept, f

        cards, heights = {}, {}
        z_top, z_bot = eye_z + 0.075, tip.z - 0.004
        cards['centre'] = card('centre', (-T / 2, float(lo[1]) - 0.05, z_bot), (T / 2, 0.0, z_top), notches(1, 0.0, eye_z + 0.05, False))
        heights['centre'] = ((z_bot - eye_z) * 1000, (z_top - eye_z) * 1000)
        zb = brow_z + CARD_BROW_UP_MM / 1000.0
        half = 0.48 * float(model.get('Temple_width_mm') or 124.0) / 1000.0
        cards['brow'] = card('brow', (-half, float(lo[1]) - 0.05, zb - T / 2), (half, face_y(half, zb), zb + T / 2), notches(2, 0.0, zb, True))
        heights['brow'] = (zb - eye_z) * 1000
        zc = eye_z - CARD_CHEEK_DOWN_MM / 1000.0
        half = 0.45 * float(model.get('Cheekbone_width_mm') or 138.4) / 1000.0
        cards['cheek'] = card('cheek', (-half, float(lo[1]) - 0.05, zc - T / 2), (half, face_y(half, zc), zc + T / 2), notches(3, 0.0, zc, True))
        heights['cheek'] = (zc - eye_z) * 1000
    finally:
        for ob in temp:
            data = ob.data if ob.name.startswith('tmp_card') else None
            bpy.data.objects.remove(ob)
            if data:
                bpy.data.meshes.remove(data)
        restore_state(context, before)
    # lay them flat on one plate: brow and cheek cards one above the other, the centre card beside them
    gap = CARD_GAP_MM / 1000.0
    allco, alltri, n, ycur, xmax = [], [], 0, 0.0, 0.0
    for name in ('brow', 'cheek', 'centre'):
        co, kept, _f = cards[name]
        if name == 'centre':
            co = np.stack([co[:, 1], co[:, 2], co[:, 0]], axis=1)      # stood on its side: a pure rotation
        used = np.unique(kept)
        c = co - co[used].min(0) + (np.array([xmax + gap, 0.0, 0.0]) if name == 'centre' else np.array([0.0, ycur, 0.0]))
        if name != 'centre':
            ycur = c[used][:, 1].max() + gap
            xmax = max(xmax, c[used][:, 0].max())
        allco.append(c)
        alltri.append(kept + n)
        n += len(c)
    co, tri = np.vstack(allco), np.vstack(alltri)
    kept, facts = analyse_solid(co, tri)
    facts['cards'] = {k: {'pieces': v[2]['pieces_kept'], 'open_edges': v[2]['open_edges']} for k, v in cards.items()}
    facts['heights_mm'] = heights
    ps = print_settings()
    fmt = ps.file_format if ps is not None else 'STL'
    names = []
    if fmt in ('STL', 'BOTH'):
        write_stl(os.path.join(folder, 'profile_cards.stl'), co, kept)
        names.append('profile_cards.stl')
    if fmt in ('3MF', 'BOTH'):
        write_3mf(os.path.join(folder, 'profile_cards.3mf'), [('profile_cards', co, kept)])
        names.append('profile_cards.3mf')
    path = os.path.join(folder, names[0])
    bad = [k for k, v in facts['cards'].items() if v['pieces'] != 1 or v['open_edges']]
    with open(os.path.join(folder, 'report.txt'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join([
            'Hand mask face fit %s - profile cards' % VERSION, time.strftime('%d %B %Y %H:%M'), '',
            '%s (millimetres, 1:1): three flat %.0f mm cards on one plate. Print them lying flat, with no supports.' % (', '.join(names), CARD_MM),
            'The inside edge of each card is the outline of the model face, with no padding gap, so it should touch the real face.',
            'Count the notches on the outside edge:',
            '  1 notch   down the centre line, from %.0f mm above the eye line to the nose tip' % heights['centre'][1],
            '  2 notches across the brow, %.0f mm above the eye line (%.0f mm above the brow line)' % (heights['brow'], CARD_BROW_UP_MM),
            '  3 notches across the cheeks, %.0f mm below the eye line' % -heights['cheek'],
            'Sand every edge and tip first. Close your eyes while you bring a card to your face, and do not press.', '',
            'Plate           %.1f x %.1f mm, %.1f mm thick' % (facts['width_mm'], facts['depth_mm'], facts['height_mm']),
            'Volume          %.1f cm3' % facts['volume_cm3'],
            'Watertight      %s' % ('yes' if facts['open_edges'] == 0 else 'NO - %d open edges' % facts['open_edges']),
            'Separate pieces %d (one per card)' % facts['pieces_kept'],
            'Warnings        %s' % ('none' if not bad else 'the %s card is not one clean piece' % ' and '.join(bad))]) + '\n')
    bpy.data.scenes[SCENE]['last_export'] = folder
    return path, facts


# ---- replacing the hands with the user's own model ----------------------------------------------------------
MODEL_FORMATS = ('.stl', '.obj', '.ply', '.glb', '.gltf', '.fbx')
MODEL_KEYS = ('size', 'side', 'height', 'toward', 'tilt', 'roll', 'turn')
MODEL_SIZE_OK = (0.08, 0.45)           # a model whose longest side is outside this (metres) is resized to the face
FACE_COVER = 1.3                       # 'Size to face' makes the model this many head widths wide
SEAT_SAMPLES = 20000                   # points on the model used to find where it first touches the face
MODEL_TOWARD_MM = 10.0                 # starting depth into the face, past first contact
_cache = {}


def model_settings():
    scene = bpy.data.scenes.get(SCENE)
    return getattr(scene, 'fv_model', None) if scene else None


def face_centre():
    """The middle of the face: on the centre line, halfway between the brow line and the chin (world, metres)."""
    g = guide_objects()
    if 'BROW' in g and 'CHIN' in g:
        return 0.0, (g['BROW'].matrix_world.translation.z + g['CHIN'].matrix_world.translation.z) / 2.0
    return 0.0, 1.5085


def _head_tree():
    """A ray-casting structure for the head, rebuilt only when the head changes. Returns (tree, front y)."""
    import numpy as np
    from mathutils.bvhtree import BVHTree
    head = bpy.data.objects['VIEW_Head_and_Neck']
    key = (head.data.name, len(head.data.vertices), head.get('built_for_json', ''), head.get('scan_sig', ''))
    if _cache.get('head_key') != key:
        mat = np.array(head.matrix_world)
        co = _basis(head) @ mat[:3, :3].T + mat[:3, 3]
        _cache['head_tree'] = BVHTree.FromPolygons(co.tolist(), [tuple(pl.vertices) for pl in head.data.polygons])
        _cache['head_box'] = (co.min(0), co.max(0))
        _cache['head_key'] = key
    return _cache['head_tree'], _cache['head_box']


def _model_samples(ob):
    """Points spread evenly over the model's surface, in its own coordinates."""
    import numpy as np
    me = ob.data
    key = (me.name, len(me.vertices), len(me.polygons))
    if _cache.get('samples_key') != key:
        co = _basis(ob)
        me.calc_loop_triangles()
        tri = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
        me.loop_triangles.foreach_get('vertices', tri)
        v = co[tri.reshape(-1, 3)]
        area = np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1)
        rng = np.random.default_rng(1)
        pick = rng.choice(len(v), SEAT_SAMPLES, p=area / area.sum())
        r1, r2 = np.sqrt(rng.random(SEAT_SAMPLES)), rng.random(SEAT_SAMPLES)
        pts = (1 - r1)[:, None] * v[pick, 0] + (r1 * (1 - r2))[:, None] * v[pick, 1] + (r1 * r2)[:, None] * v[pick, 2]
        _cache['samples'] = np.concatenate([pts, co[::max(1, len(co) // SEAT_SAMPLES)]])
        _cache['samples_key'] = key
    return _cache['samples']


def seat_depth(ob, rot3, x, z):
    """How far toward the face (world y) the model's origin can travel before the model first touches the head.

    rot3 is the model's rotation and scale. Returns (y of the origin at first contact, True), or
    (a position just in front of the head, False) when the model would miss the head altogether.
    """
    tree, (lo, hi) = _head_tree()
    pts = _model_samples(ob) @ rot3.T
    y0 = float(lo[1] - 0.05 - pts[:, 1].max())           # start with the whole model in front of the head
    pts = pts + (x, y0, z)
    near = pts[(pts[:, 0] > lo[0]) & (pts[:, 0] < hi[0]) & (pts[:, 2] > lo[2]) & (pts[:, 2] < hi[2])]
    best, toward = None, Vector((0.0, 1.0, 0.0))
    for q in near.tolist():
        hit = tree.ray_cast(q, toward)
        if hit[0] is not None and (best is None or hit[3] < best):
            best = hit[3]
    if best is None:
        return y0 + 0.05, False
    return y0 + best, True


def apply_model(context=None):
    """Places the user's model from the sidebar numbers: size, turn, position, then seated against the face."""
    import numpy as np
    ob, ms = custom_model(), model_settings()
    if ob is None or ms is None or _cache.get('busy'):
        return
    scale = (ms.size / 1000.0) / float(ob['native_size_m'])
    eul = Euler((math.radians(ms.tilt), math.radians(ms.roll), math.radians(ms.turn)), 'XYZ')
    rot3 = np.array(eul.to_matrix()) * scale
    cx, cz = face_centre()
    x, z = cx + ms.side / 1000.0, cz + ms.height / 1000.0
    y, touching = seat_depth(ob, rot3, x, z)
    ob.rotation_mode = 'XYZ'
    ob.rotation_euler = eul
    ob.scale = (scale, scale, scale)
    ob.location = (x, y + (ms.toward / 1000.0 if touching else 0.0), z)
    bpy.data.scenes[SCENE]['custom_touching'] = bool(touching)
    try:
        update_print_helpers(context)
    except Exception as exc:
        print('Print preview note:', exc)


def _model_changed(self, context):
    apply_model(context)


def model_extent(ob, ms=None):
    """Width, height and depth of the model as placed, in metres."""
    import numpy as np
    pts = _model_samples(ob) @ np.array(ob.matrix_basis)[:3, :3].T
    return pts.max(0) - pts.min(0)


def read_model_file(context, filepath):
    """Reads every mesh in a model file as one set of triangles, in the file's own units (Z up).

    Nothing the importer creates is left behind. Returns (vertices N x 3, triangles M x 3).
    """
    import numpy as np
    ext = os.path.splitext(filepath)[1].lower()
    readers = {'.stl': lambda: bpy.ops.wm.stl_import(filepath=filepath), '.obj': lambda: bpy.ops.wm.obj_import(filepath=filepath),
               '.ply': lambda: bpy.ops.wm.ply_import(filepath=filepath), '.glb': lambda: bpy.ops.import_scene.gltf(filepath=filepath),
               '.gltf': lambda: bpy.ops.import_scene.gltf(filepath=filepath), '.fbx': lambda: bpy.ops.wm.fbx_import(filepath=filepath)}
    if ext not in readers:
        raise ValueError('This file type is not supported. Use one of: ' + ', '.join(MODEL_FORMATS))
    if not os.path.isfile(filepath):
        raise ValueError('The file was not found: ' + filepath)
    kinds = ('objects', 'meshes', 'materials', 'images', 'textures', 'armatures', 'cameras', 'lights', 'curves', 'actions', 'collections', 'node_groups')
    before = {k: {i.name for i in getattr(bpy.data, k)} for k in kinds}
    active = context.view_layer.objects.active
    selected = [o for o in context.view_layer.objects if o.select_get()]
    cos, tris, n = [], [], 0
    try:
        try:
            readers[ext]()
        except RuntimeError as exc:
            raise ValueError('Blender could not read this file: ' + str(exc).strip().splitlines()[-1])
        context.view_layer.update()
        dg = context.evaluated_depsgraph_get()
        dg.update()
        for o in bpy.data.objects:
            if o.name not in before['objects'] and o.type == 'MESH' and len(o.data.polygons):
                co, tri = world_arrays(o, dg)
                if len(tri):
                    cos.append(co)
                    tris.append(tri + n)
                    n += len(co)
    finally:
        for o in [o for o in bpy.data.objects if o.name not in before['objects']]:
            bpy.data.objects.remove(o)
        for _ in range(2):
            for k in kinds[1:]:
                store = getattr(bpy.data, k)
                for item in [i for i in store if i.name not in before[k] and i.users == 0]:
                    store.remove(item)
        for o in selected:
            try:
                o.select_set(True)
            except RuntimeError:
                pass
        context.view_layer.objects.active = active
    if not tris:
        raise ValueError('No solid shape was found in this file.')
    return np.vstack(cos), np.vstack(tris)


def replace_model(context, filepath):
    """Loads a model file to stand in for the two hands, sizes it, centres it on the face and seats it.

    Units are worked out from the size of the model: a mask is between 80 and 450 mm on its longest side,
    so a file whose numbers only make sense as millimetres, centimetres or metres is read that way. A model
    that still falls outside that range is resized to FACE_COVER head widths. The model's centre of mass is
    put on the middle of the face (centre line; halfway between brow and chin), and the model is then moved
    toward the face until it first touches, plus MODEL_TOWARD_MM. Returns a dict of facts.
    """
    import bmesh
    import numpy as np
    scene = bpy.data.scenes[SCENE]
    ms = model_settings()
    co, tri = read_model_file(context, filepath)
    _cache.pop('samples_key', None)          # the stored surface points belong to the previous model
    longest = float((co.max(0) - co.min(0)).max())
    if longest <= 0:
        raise ValueError('The model in this file has no size.')
    unit, unit_name = (0.001, 'millimetres') if longest > 60 else (0.01, 'centimetres') if longest > 6 else (1.0, 'metres')
    co = co * unit
    me = mesh_from_arrays(CUSTOM + '_new', co, tri)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=longest * unit * 1e-6)     # weld seams so a closed shape reads as closed
    bm.to_mesh(me)
    bm.free()
    me.update(calc_edges=True)
    co = _basis(type('o', (), {'data': me}))
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, dtype=np.int32)
    me.loop_triangles.foreach_get('vertices', tri)
    tri = tri.reshape(-1, 3)
    _kept, facts = analyse_solid(co, tri)
    v = co[tri]
    signed = np.einsum('ij,ij->i', v[:, 0], np.cross(v[:, 1], v[:, 2])) / 6.0
    closed = facts['open_edges'] == 0 and abs(signed.sum()) > 1e-12
    if closed:                               # centre of mass of the solid
        if signed.sum() < 0:                 # inside out: turn the surface the right way round
            me.flip_normals()
            signed = -signed
        centre = (signed[:, None] * v.sum(1) / 4.0).sum(0) / signed.sum()
    else:                                    # an open surface has no volume: use the centre of its area
        area = np.linalg.norm(np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), axis=1)
        centre = (area[:, None] * v.mean(1)).sum(0) / area.sum()
    co = co - centre
    me.vertices.foreach_set('co', co.astype(np.float32).ravel())
    me.update()

    cut = bool_state()
    old = bpy.data.objects.get(CUSTOM)
    if old:
        old_mesh = old.data
        bpy.data.objects.remove(old)
        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
    me.name = CUSTOM + '_mesh'
    mat = bpy.data.materials.get('VIEW_Hand_material')
    if mat:
        me.materials.append(mat)
    ob = bpy.data.objects.new(CUSTOM, me)
    (bpy.data.collections.get('VIEW_Model') or scene.collection).objects.link(ob)
    mod = ob.modifiers.new(BOOL, 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.object = bpy.data.objects['VIEW_Face_Cutter']
    clean = closed and facts['pinched_edges'] == 0
    mod.solver = hands()[0].modifiers[BOOL].solver if clean else 'EXACT'
    mod.show_viewport = mod.show_render = cut
    size = co.max(0) - co.min(0)
    native = float(size.max())
    ob['native_size_m'] = native
    ob['file_longest'] = longest
    ob['auto_unit'] = unit
    ob['source_file'] = os.path.basename(filepath)
    ob['units'] = unit_name
    ob['closed'] = bool(closed)
    ob['note'] = 'A model loaded with Replace with new model. Its origin is its centre of mass.'
    scene['custom_model'] = 1

    resized = not (MODEL_SIZE_OK[0] <= native <= MODEL_SIZE_OK[1])
    _cache['busy'] = True
    try:
        ms.side = ms.height = ms.tilt = ms.roll = ms.turn = 0.0
        ms.units = 'AUTO'
        ms.toward = MODEL_TOWARD_MM
        ms.size = native * 1000.0
    finally:
        _cache['busy'] = False
    if resized:
        size_to_face(context)
    set_mode(scene.get('viewer_mode') if scene.get('viewer_mode') in ('FACE_GHOST', 'HANDS_GHOST', 'CUT') else 'SOLID')   # a view that shows the model
    apply_model(context)
    w, d, h = model_extent(ob)
    return {'file': ob['source_file'], 'units': unit_name, 'closed': bool(closed), 'resized': resized, 'triangles': int(len(tri)),
            'width_mm': float(w) * 1000, 'height_mm': float(h) * 1000, 'depth_mm': float(d) * 1000,
            'touching': bool(scene.get('custom_touching'))}


def size_to_face(context):
    """Scales the model so that, as turned, it is FACE_COVER head widths wide."""
    ob, ms = custom_model(), model_settings()
    if ob is None:
        return
    width = float(model_extent(ob)[0]) / float(ob.scale[0]) if ob.scale[0] else 0.0     # width at scale 1
    if width <= 0:
        return
    head_w = model_measurements().get('Head_width_mm') or 150.0
    target = FACE_COVER * head_w / 1000.0
    ms.size = min(max(target / width * float(ob['native_size_m']) * 1000.0, 20.0), 1000.0)


def restore_hands(context):
    """Removes the user's model and brings the two hands back."""
    scene = bpy.data.scenes[SCENE]
    cut = bool_state()
    ob = bpy.data.objects.get(CUSTOM)
    if ob:
        me = ob.data
        bpy.data.objects.remove(ob)
        if me.users == 0:
            bpy.data.meshes.remove(me)
    scene['custom_model'] = 0
    _cache.pop('samples_key', None)
    set_bool(cut)
    set_mode(scene.get('viewer_mode', 'SOLID') if scene.get('viewer_mode') != 'PRINT' else 'SOLID')


UNIT_M = {'MM': 0.001, 'CM': 0.01, 'IN': 0.0254, 'M': 1.0}


def _units_changed(self, context):
    """Re-reads the loaded model's size in the units the user picked."""
    ob, ms = custom_model(), model_settings()
    if ob is None or _cache.get('busy') or 'file_longest' not in ob:
        return
    factor = float(ob.get('auto_unit', 0.001)) if ms.units == 'AUTO' else UNIT_M[ms.units]
    ms.size = min(max(float(ob['file_longest']) * factor * 1000.0, 20.0), 1000.0)


class FVModelSettings(bpy.types.PropertyGroup):
    units: bpy.props.EnumProperty(name='Units', items=[('AUTO', 'Automatic', 'Work the units out from the size of the model'), ('MM', 'Millimetres', ''),
                                                       ('CM', 'Centimetres', ''), ('IN', 'Inches', ''), ('M', 'Metres', '')],
                                  default='AUTO', update=_units_changed, description='What the numbers in the model file mean. Changing this resizes the model')
    size: bpy.props.FloatProperty(name='Size', default=200.0, min=20.0, max=1000.0, precision=0, step=100, update=_model_changed,
                                  description='Length of the model\'s longest side, in mm. The whole model scales with it')
    side: bpy.props.FloatProperty(name='Left / right', default=0.0, min=-100.0, max=100.0, precision=0, step=100, update=_model_changed,
                                  description='Moves the model sideways from the centre line of the face, in mm. Positive is toward the wearer\'s left')
    height: bpy.props.FloatProperty(name='Up / down', default=0.0, min=-150.0, max=150.0, precision=0, step=100, update=_model_changed,
                                    description='Moves the model up or down from the middle of the face, in mm')
    toward: bpy.props.FloatProperty(name='Toward face', default=MODEL_TOWARD_MM, min=-30.0, max=80.0, precision=0, step=100, update=_model_changed,
                                    description='How far the model is pushed into the face past the point where it first touches, in mm. 0 = just touching')
    tilt: bpy.props.FloatProperty(name='Tilt', default=0.0, min=-180.0, max=180.0, precision=0, step=100, update=_model_changed,
                                  description='Tips the model forward or back, in degrees')
    roll: bpy.props.FloatProperty(name='Roll', default=0.0, min=-180.0, max=180.0, precision=0, step=100, update=_model_changed,
                                  description='Rolls the model like a steering wheel as seen from the front, in degrees')
    turn: bpy.props.FloatProperty(name='Turn', default=0.0, min=-180.0, max=180.0, precision=0, step=100, update=_model_changed,
                                  description='Turns the model to the left or right, in degrees')


class FV_OT_replace(bpy.types.Operator):
    bl_idname = 'faceviewer.replace'
    bl_label = 'Replace with new model'
    bl_description = 'Choose a 3D model file (STL, OBJ, PLY, GLB or FBX) to use instead of the two hands. It is sized, centred on the face and seated against it for you'
    bl_options = {'REGISTER', 'UNDO'}
    filepath: bpy.props.StringProperty(subtype='FILE_PATH')
    filter_glob: bpy.props.StringProperty(default=';'.join('*' + e for e in MODEL_FORMATS), options={'HIDDEN'})

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        ok, value = _busy(context, lambda: replace_model(context, bpy.path.abspath(self.filepath)))
        if not ok:
            self.report({'ERROR'}, value)
            return {'CANCELLED'}
        self.report({'INFO'} if value['closed'] and value['touching'] else {'WARNING'},
                    'Loaded %s, read as %s: %.0f x %.0f x %.0f mm%s%s' % (
                        value['file'], value['units'], value['width_mm'], value['height_mm'], value['depth_mm'],
                        ' (resized to the face)' if value['resized'] else '', '' if value['closed'] else '. It is not a closed solid'))
        return {'FINISHED'}


class FV_OT_hands(bpy.types.Operator):
    bl_idname = 'faceviewer.hands'
    bl_label = 'Back to the hands'
    bl_description = 'Remove your own model and bring the two hands back. To use your model again, load its file again'
    bl_options = {'REGISTER', 'UNDO'}

    def execute(self, context):
        restore_hands(context)
        return {'FINISHED'}


class FV_OT_modelturn(bpy.types.Operator):
    bl_idname = 'faceviewer.modelturn'
    bl_label = 'Quarter turn'
    bl_description = 'Turn your model a quarter turn (90 degrees) this way. Use these if the model came in lying down or facing the wrong way'
    bl_options = {'REGISTER', 'UNDO'}
    axis: bpy.props.StringProperty()

    def execute(self, context):
        ms = model_settings()
        if custom_model() is None or self.axis not in ('tilt', 'roll', 'turn'):
            return {'CANCELLED'}
        value = getattr(ms, self.axis) + 90.0
        setattr(ms, self.axis, value - 360.0 if value > 180.0 else value)
        return {'FINISHED'}


class FV_OT_modelfit(bpy.types.Operator):
    bl_idname = 'faceviewer.modelfit'
    bl_label = 'Place model'
    bl_description = 'Centre: put the model\'s centre of mass back on the middle of the face. Size: make the model 1.3 head widths wide'
    bl_options = {'REGISTER', 'UNDO'}
    action: bpy.props.StringProperty()

    def execute(self, context):
        ms = model_settings()
        if custom_model() is None:
            return {'CANCELLED'}
        if self.action == 'SIZE':
            size_to_face(context)
        else:
            _cache['busy'] = True
            try:
                ms.side = ms.height = 0.0
            finally:
                _cache['busy'] = False
            apply_model(context)
        return {'FINISHED'}


class FVPrintSettings(bpy.types.PropertyGroup):
    join: bpy.props.BoolProperty(name='Join at index fingers', default=False, update=_print_changed,
                                 description='Lean the fingers in very slightly so the index fingertips overlap and fuse, with no added material. The mask then exports as one part')
    join_overlap: bpy.props.FloatProperty(name='Join overlap', default=1.5, min=0.5, max=4.0, precision=1, step=50, update=_print_changed,
                                          description='How far each index fingertip pushes into the other, in mm. More is stronger but leans the fingers further')
    strap: bpy.props.BoolProperty(name='Side strap', default=False, update=_print_changed,
                                  description='Cut a strap fixing near the outer edge of each hand: a slot for 1 inch strap, or a small hole for elastic cord')
    strap_style: bpy.props.EnumProperty(name='Strap', default='SLOT', update=_print_changed,
                                        items=[('SLOT', '1 inch strap slot', 'A 27 x 4 mm slot for 1 inch elastic or hook-and-loop strap'),
                                               ('CORD', 'Cord pin holes', 'A small round pin hole on each side to glue thin elastic cord into')],
                                        description='What the strap fixing is for')
    cord_hole: bpy.props.FloatProperty(name='Hole size', default=1.5, min=0.8, max=5.0, precision=1, step=10, update=_print_changed,
                                       description='Diameter of the cord holes, in mm. About 0.3 mm more than the cord')
    strap_depth: bpy.props.FloatProperty(name='Cut depth', default=0.0, min=0.0, max=40.0, precision=0, step=100, update=_print_changed,
                                         description='0 = right through the hand. Otherwise a blind pocket this deep (mm), cut in from the back (face side) so nothing shows on the front')
    strap_height: bpy.props.FloatProperty(name='Up / down (Z)', default=0.0, min=-60.0, max=60.0, precision=0, step=100, update=_print_changed,
                                          description='Height of the middle of the strap cut above the eye line, in mm (negative = below it)')
    strap_inset: bpy.props.FloatProperty(name='In from edge (X)', default=12.0, min=3.0, max=60.0, precision=0, step=100, update=_print_changed,
                                         description='How far the strap cut sits in from the outer edge of each hand, in mm (moves it toward the nose)')
    nostril_gap: bpy.props.FloatProperty(name='Nostril gap', default=0.0, min=0.0, max=25.0, precision=1, step=100, update=_print_changed,
                                         description='Clear a breathing space of this radius (mm) around the base of the nostrils. 0 = none')
    shell: bpy.props.BoolProperty(name='Hollow shell', default=False, update=_print_changed,
                                  description='Export hollow parts with a wall of the thickness below instead of solid parts')
    shell_wall: bpy.props.FloatProperty(name='Shell wall', default=2.4, min=1.6, max=6.0, precision=1, step=20, update=_print_changed,
                                        description='Wall thickness of the hollow shell, in mm')
    eye: bpy.props.BoolProperty(name='Eye openings', default=False, update=_print_changed,
                                description='Cut an opening through the mask in front of each eye. Widen them until they meet for one long slit')
    eye_width: bpy.props.FloatProperty(name='Opening width', default=30.0, min=6.0, max=90.0, precision=0, step=100, update=_print_changed,
                                       description='Width of each eye opening, in mm. At about the eye spacing the two openings join into one slit')
    eye_height: bpy.props.FloatProperty(name='Opening height', default=12.0, min=3.0, max=50.0, precision=0, step=100, update=_print_changed,
                                        description='Height of each eye opening, in mm')
    eye_spacing: bpy.props.FloatProperty(name='Eye spacing', default=64.0, min=40.0, max=90.0, precision=0, step=100, update=_print_changed,
                                         description='Distance between the centres of your pupils, in mm. Also used by the sight check')
    eye_up: bpy.props.FloatProperty(name='Up / down', default=0.0, min=-25.0, max=25.0, precision=0, step=100, update=_print_changed,
                                    description='Moves the eye openings above or below the eye line, in mm')
    strap_top: bpy.props.BoolProperty(name='Top strap slots', default=False, update=_print_changed,
                                      description='Cut a 27 x 4 mm slot near the top edge on each side, for a strap that goes over the head and stops the mask sliding down')
    strap_top_x: bpy.props.FloatProperty(name='From centre', default=45.0, min=15.0, max=110.0, precision=0, step=100, update=_print_changed,
                                         description='How far each top slot sits from the centre line, in mm')
    strap_top_inset: bpy.props.FloatProperty(name='Below top edge', default=12.0, min=6.0, max=40.0, precision=0, step=100, update=_print_changed,
                                             description='How far each top slot sits below the top edge of the mask at that point, in mm')
    brace: bpy.props.BoolProperty(name='Bridge at the join', default=False, update=_print_changed,
                                  description='Add a small bridge of material behind the index fingertips to make the joined mask stronger. This does add material')
    brace_size: bpy.props.FloatProperty(name='Bridge size', default=10.0, min=4.0, max=30.0, precision=0, step=100, update=_print_changed,
                                        description='Half-width of the bridge, in mm. It is half as tall and half as deep')
    brace_up: bpy.props.FloatProperty(name='Bridge up / down', default=-4.0, min=-40.0, max=20.0, precision=0, step=100, update=_print_changed,
                                      description='Moves the bridge up or down from the point where the fingertips meet, in mm')
    brace_back: bpy.props.FloatProperty(name='Bridge toward face', default=4.0, min=-10.0, max=20.0, precision=0, step=100, update=_print_changed,
                                        description='Moves the bridge back toward the face, where it is hidden behind the fingers, in mm')
    pads: bpy.props.BoolProperty(name='Padding pockets', default=False, update=_print_changed,
                                 description='Cut three shallow round pockets into the recess (forehead and both cheeks) to seat foam pads')
    pad_size: bpy.props.FloatProperty(name='Pad width', default=25.0, min=10.0, max=50.0, precision=0, step=100, update=_print_changed,
                                      description='Diameter of each padding pocket, in mm')
    pad_depth: bpy.props.FloatProperty(name='Pad depth', default=3.0, min=1.0, max=10.0, precision=1, step=50, update=_print_changed,
                                       description='How much deeper than the recess each pocket is cut, in mm')
    pad_brow_up: bpy.props.FloatProperty(name='Forehead height', default=25.0, min=0.0, max=60.0, precision=0, step=100, update=_print_changed,
                                         description='Height of the forehead pocket above the brow line, in mm')
    pad_cheek_x: bpy.props.FloatProperty(name='Cheeks apart', default=45.0, min=20.0, max=70.0, precision=0, step=100, update=_print_changed,
                                         description='How far each cheek pocket sits from the centre line, in mm')
    pad_cheek_down: bpy.props.FloatProperty(name='Cheeks down', default=35.0, min=10.0, max=60.0, precision=0, step=100, update=_print_changed,
                                            description='How far the cheek pockets sit below the eye line, in mm')
    drain: bpy.props.BoolProperty(name='Drain holes', default=False, update=_print_changed,
                                  description='Hollow shell only: drill a hole at the lowest and the highest point of each hollow, out through the side that faces the wearer, so resin can drain')
    drain_size: bpy.props.FloatProperty(name='Hole width', default=4.0, min=2.0, max=10.0, precision=1, step=50, update=_print_changed,
                                        description='Diameter of the drain holes, in mm')
    infill: bpy.props.FloatProperty(name='Infill %', default=15.0, min=0.0, max=100.0, precision=0, step=100,
                                    description='The infill you will slice with. Only used to estimate the printed weight')
    bed: bpy.props.EnumProperty(name='Printer', items=[(k, v[0], '%d x %d x %d mm' % v[1:] if k != 'CUSTOM' else 'Type the size of your printer bed') for k, v in BEDS.items()],
                                default='MK4', description='Your printer. The print check tells you whether each part fits its bed')
    bed_x: bpy.props.FloatProperty(name='Bed width', default=250.0, min=50.0, max=2000.0, precision=0, step=100, description='Width of the printer bed, in mm')
    bed_y: bpy.props.FloatProperty(name='Bed depth', default=210.0, min=50.0, max=2000.0, precision=0, step=100, description='Depth of the printer bed, in mm')
    bed_z: bpy.props.FloatProperty(name='Print height', default=210.0, min=50.0, max=2000.0, precision=0, step=100, description='Tallest print the printer can make, in mm')
    orient: bpy.props.EnumProperty(name='Lay parts', items=[('AS_POSED', 'As posed (upright)', 'Export the parts standing as they are worn. Turn them in your slicer'),
                                                            ('BACK_DOWN', 'Face side down', 'Export the parts lying down with the side that faces the wearer on the bed'),
                                                            ('FRONT_DOWN', 'Front down', 'Export the parts lying down with the front of the mask on the bed')],
                                   default='AS_POSED', description='Which way up the exported files lie. Your slicer can still turn them')
    file_format: bpy.props.EnumProperty(name='File type', items=[('STL', 'STL', 'The usual file for slicers. It does not record its units; these are millimetres'),
                                                                 ('3MF', '3MF', 'A newer file type that records that it is in millimetres'), ('BOTH', 'Both', 'Write an STL and a 3MF of each part')],
                                        default='STL', description='File type for the exports')
    fit_contact: bpy.props.BoolProperty(name='Contact areas only', default=False,
                                        description='Fit-test shell: keep only the parts of the face the mask rests on, for a smaller and faster test print')
    fit_margin: bpy.props.FloatProperty(name='Margin', default=8.0, min=0.0, max=40.0, precision=0, step=100,
                                        description='Fit-test shell: how far beyond the contact areas the shell extends, in mm. Smaller prints faster; larger is easier to hold and more likely to be one piece')


class FV_OT_mode(bpy.types.Operator):
    bl_idname = 'faceviewer.mode'
    bl_label = 'Change fit view'
    bl_description = 'Switch what is shown'
    mode: bpy.props.StringProperty()

    def execute(self, context):
        if self.mode == 'PRINT' and not any(o.name.startswith(RESULT_PREFIX) for o in bpy.data.objects):
            self.report({'WARNING'}, 'Click Check for printing first.')
            return {'CANCELLED'}
        set_mode(self.mode)
        return {'FINISHED'}


class FV_OT_boolean(bpy.types.Operator):
    bl_idname = 'faceviewer.boolean'
    bl_label = 'Toggle Boolean preview'
    bl_description = 'Show or hide the face recess cut into the hands. Reversible: nothing is permanently cut'

    def execute(self, context):
        set_bool(not bool_state())
        return {'FINISHED'}


class FV_OT_guides(bpy.types.Operator):
    bl_idname = 'faceviewer.guides'
    bl_label = 'Toggle guide points'
    bl_description = 'Show or hide the measurement guide points'

    def execute(self, context):
        c = bpy.data.collections.get('VIEW_Landmarks')
        if c:
            c.hide_viewport = not c.hide_viewport
            c.hide_render = c.hide_viewport
        return {'FINISHED'}


def named_objects():
    coll = bpy.data.collections.get('VIEW_Landmarks')
    obs = list(coll.objects) if coll else []
    return obs + [o for o in (bpy.data.objects.get('VIEW_THUMB_%s_DRAG' % s) for s in ('Left', 'Right')) if o]


class FV_OT_names(bpy.types.Operator):
    bl_idname = 'faceviewer.names'
    bl_label = 'Toggle point names'
    bl_description = 'Show or hide the name next to each guide point and thumb handle'

    def execute(self, context):
        obs = named_objects()
        state = not (obs and obs[0].show_name)
        for o in obs:
            o.show_name = state
        return {'FINISHED'}


class FV_OT_bounds(bpy.types.Operator):
    bl_idname = 'faceviewer.bounds'
    bl_label = 'Toggle hand dimension boxes'
    bl_description = 'Show or hide a box around each hand'

    def execute(self, context):
        hs = mask_parts()
        state = not (hs and hs[0].show_bounds)
        for ob in hs:
            ob.show_bounds = state
            ob.display_bounds_type = 'BOX'
        return {'FINISHED'}


class FV_OT_wrist(bpy.types.Operator):
    bl_idname = 'faceviewer.wrist'
    bl_label = 'Set wrist trim'
    bl_description = 'No wrist: cut both wrists off cleanly where the hand begins. Full wrist: put them back'
    full: bpy.props.BoolProperty()

    def execute(self, context):
        ctrl = bpy.data.objects.get('VIEW_FIT_CONTROL')
        if not ctrl or 'Wrist_trim_mm' not in ctrl:
            return {'CANCELLED'}
        ctrl['Wrist_trim_mm'] = float(ctrl.get('Wrist_full_mm', 0.0)) if self.full else 0.0
        ctrl.update_tag()
        for area in context.screen.areas:
            area.tag_redraw()
        return {'FINISHED'}


def _busy(context, work):
    """Runs work() with a wait cursor; returns (ok, value or message)."""
    win = context.window
    if win:
        win.cursor_set('WAIT')
    try:
        return True, work()
    except ValueError as exc:
        return False, str(exc)
    finally:
        if win:
            win.cursor_set('DEFAULT')


def _open_folder(folder):
    if not bpy.app.background:
        try:
            bpy.ops.wm.path_open(filepath=folder)
        except Exception as exc:
            print('Could not open the folder:', exc)


class FV_OT_walls(bpy.types.Operator):
    bl_idname = 'faceviewer.walls'
    bl_label = 'Check for printing'
    bl_description = 'Build the parts with every print option applied, check they are watertight and in one piece, and mark thin walls in red. Takes 20 seconds to a few minutes'

    def execute(self, context):
        ok, value = _busy(context, lambda: check_walls(context))
        if not ok:
            self.report({'ERROR'}, value)
            return {'CANCELLED'}
        self.report({'INFO'}, 'Print check done.')
        return {'FINISHED'}


class FV_OT_thin(bpy.types.Operator):
    bl_idname = 'faceviewer.thin'
    bl_label = 'Toggle thin-wall markers'
    bl_description = 'Show or hide the red markers from the last print check'

    def execute(self, context):
        ob = bpy.data.objects.get(THIN_OBJ)
        if ob:
            ob.hide_viewport = not ob.hide_viewport
        return {'FINISHED'}


class FV_OT_export(bpy.types.Operator):
    bl_idname = 'faceviewer.export'
    bl_label = 'Export for printing'
    bl_description = 'Write the parts, with the recess, wrist trim and every print option applied, as STL files in millimetres, plus a report'

    def execute(self, context):
        ok, value = _busy(context, lambda: export_for_printing(context))
        if not ok:
            self.report({'ERROR'}, value)
            return {'CANCELLED'}
        folder, _result, warnings = value
        if warnings:
            self.report({'WARNING'}, 'Exported with warnings: read report.txt before printing.')
        else:
            self.report({'INFO'}, 'Exported to ' + folder)
        _open_folder(folder)
        return {'FINISHED'}


class FV_OT_fittest(bpy.types.Operator):
    bl_idname = 'faceviewer.fittest'
    bl_label = 'Export fit-test shell'
    bl_description = 'Write a thin shell of the recess surface as an STL: a test print to hold against the face before printing the mask'

    def execute(self, context):
        ok, value = _busy(context, lambda: export_fit_test(context))
        if not ok:
            self.report({'ERROR'}, value)
            return {'CANCELLED'}
        path, facts = value
        self.report({'WARNING'} if facts['pieces_kept'] > 1 else {'INFO'},
                    'Exported %s: %.0f cm3, %d piece%s' % (path, facts['volume_cm3'], facts['pieces_kept'], '' if facts['pieces_kept'] == 1 else 's'))
        _open_folder(os.path.dirname(path))
        return {'FINISHED'}


class FV_OT_cards(bpy.types.Operator):
    bl_idname = 'faceviewer.cards'
    bl_label = 'Export profile cards'
    bl_description = 'Write three flat cards, each the outline of the face along one line: a one-hour check before the fit-test shell'

    def execute(self, context):
        ok, value = _busy(context, lambda: export_profile_cards(context))
        if not ok:
            self.report({'ERROR'}, value)
            return {'CANCELLED'}
        path, facts = value
        self.report({'WARNING'} if facts['pieces_kept'] != 3 else {'INFO'}, 'Exported %s: %d cards' % (path, facts['pieces_kept']))
        _open_folder(os.path.dirname(path))
        return {'FINISHED'}


class FV_OT_resize(bpy.types.Operator):
    bl_idname = 'faceviewer.resize'
    bl_label = 'Resize head to these numbers'
    bl_description = 'Rebuild the head and the face recess from the measurements typed above. Takes a few seconds'

    def execute(self, context):
        win = context.window
        if win:
            win.cursor_set('WAIT')
        try:
            resize_head(context)
        except ValueError as exc:
            self.report({'ERROR'}, str(exc))
            return {'CANCELLED'}
        finally:
            if win:
                win.cursor_set('DEFAULT')
        update_print_helpers(context)
        self.report({'INFO'}, 'Head resized. Press Ctrl+S to keep it.')
        return {'FINISHED'}


class FV_OT_revert(bpy.types.Operator):
    bl_idname = 'faceviewer.revert'
    bl_label = 'Put the numbers back'
    bl_description = 'Set the boxes back to the numbers the head was last built from'

    def execute(self, context):
        ob, built = bpy.data.objects.get(MEAS_OBJ), built_measurements()
        if ob:
            for key, value in built.items():
                ob[key] = float(value)
            ob.update_tag()
        for area in context.screen.areas:
            area.tag_redraw()
        return {'FINISHED'}


class FV_OT_go(bpy.types.Operator):
    bl_idname = 'faceviewer.go'
    bl_label = 'Go to scene 06'
    bl_description = 'Switch this window to the face fit viewer scene'

    def execute(self, context):
        sc = bpy.data.scenes.get(SCENE)
        if not sc:
            return {'CANCELLED'}
        context.window.scene = sc
        return {'FINISHED'}


# ---- a face scan in place of the measured head --------------------------------------------------------------
SCAN = 'VIEW_Scan'                       # the scan while it is being lined up
SCAN_KEYS = ('scale', 'side', 'height', 'depth', 'tilt', 'roll', 'turn')
MEASURED_MESH = 'VIEW_Head_measured_mesh'   # the measured head, kept aside while a scan stands in for it


def scan_settings():
    scene = bpy.data.scenes.get(SCENE)
    return getattr(scene, 'fv_scan', None) if scene else None


def nose_guide():
    g = guide_objects()
    return g['NOSE_TIP'].matrix_world.translation.copy() if 'NOSE_TIP' in g else Vector((0.0, -0.1597, 1.5175))


def apply_scan(context=None):
    """Places the scan being lined up: its nose tip on the model's nose tip, then the sidebar adjustments."""
    ob, ss = bpy.data.objects.get(SCAN), scan_settings()
    if ob is None or ss is None or _cache.get('busy'):
        return
    factor = 1.0 if ss.units == 'AUTO' else UNIT_M[ss.units] / float(ob.get('auto_unit', 0.001))
    s = factor * ss.scale / 100.0
    ob.rotation_mode = 'XYZ'
    ob.rotation_euler = Euler((math.radians(ss.tilt), math.radians(ss.roll), math.radians(ss.turn)), 'XYZ')
    ob.scale = (s, s, s)
    ob.location = nose_guide() + Vector((ss.side / 1000.0, -ss.depth / 1000.0, ss.height / 1000.0))


def _scan_changed(self, context):
    apply_scan(context)


def load_scan(context, filepath):
    """Loads a 3D scan of a face to line up over the model head. Nothing replaces the head until use_scan.

    Units are worked out from the size (a head is 120 to 350 mm). The scan is assumed to be upright and
    facing forward; its most forward point is taken as the nose tip and put on the model's nose tip.
    """
    import bmesh
    import numpy as np
    scene = bpy.data.scenes[SCENE]
    co, tri = read_model_file(context, filepath)
    longest = float((co.max(0) - co.min(0)).max())
    if longest <= 0:
        raise ValueError('The scan in this file has no size.')
    unit, unit_name = (0.001, 'millimetres') if longest > 60 else (0.01, 'centimetres') if longest > 6 else (1.0, 'metres')
    co = co * unit
    me = mesh_from_arrays(SCAN + '_new', co, tri)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=longest * unit * 1e-6)
    bm.to_mesh(me)
    bm.free()
    me.update(calc_edges=True)
    co = _basis(type('o', (), {'data': me}))
    front = co[np.argsort(co[:, 1])[:max(3, min(30, len(co) // 200))]]      # the most forward points: the nose tip
    co = co - front.mean(0)
    me.vertices.foreach_set('co', co.astype(np.float32).ravel())
    me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.update()
    old = bpy.data.objects.get(SCAN)
    if old:
        old_mesh = old.data
        bpy.data.objects.remove(old)
        if old_mesh.users == 0:
            bpy.data.meshes.remove(old_mesh)
    me.name = SCAN + '_mesh'
    mat = bpy.data.materials.get('VIEW_Scan_material') or bpy.data.materials.new('VIEW_Scan_material')
    mat.diffuse_color = (0.25, 0.75, 0.55, 1.0)
    me.materials.append(mat)
    ob = bpy.data.objects.new(SCAN, me)
    (bpy.data.collections.get('VIEW_Model') or scene.collection).objects.link(ob)
    ob['source_file'] = os.path.basename(filepath)
    ob['units'] = unit_name
    ob['auto_unit'] = unit
    ob['note'] = 'A face scan being lined up. Use this scan as the head, or Cancel.'
    ss = scan_settings()
    _cache['busy'] = True
    try:
        ss.units = 'AUTO'
        ss.scale = 100.0
        ss.side = ss.height = ss.depth = ss.tilt = ss.roll = ss.turn = 0.0
    finally:
        _cache['busy'] = False
    apply_scan(context)
    set_mode('MEASURE')                      # head and guide points, no mask in the way
    size = co.max(0) - co.min(0)
    return {'file': ob['source_file'], 'units': unit_name, 'triangles': int(len(me.polygons)),
            'width_mm': float(size[0]) * 1000, 'height_mm': float(size[2]) * 1000, 'depth_mm': float(size[1]) * 1000}


def use_scan(context):
    """Makes the lined-up scan the head: the recess, the sight check and every other face-based feature then
    use the scanned surface. An open scan (a face with no back) is closed by running its edge straight back."""
    import numpy as np
    ob = bpy.data.objects.get(SCAN)
    head = bpy.data.objects.get('VIEW_Head_and_Neck')
    cutter = bpy.data.objects.get('VIEW_Face_Cutter')
    if not (ob and head and cutter):
        raise ValueError('Load a face scan first.')
    ss = scan_settings()
    m = np.array(ob.matrix_basis)
    co = _basis(ob) @ m[:3, :3].T + m[:3, 3]
    ob.data.calc_loop_triangles()
    tri = np.empty(len(ob.data.loop_triangles) * 3, dtype=np.int32)
    ob.data.loop_triangles.foreach_get('vertices', tri)
    tri = tri.reshape(-1, 3)
    n = len(co)
    edges = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    lo_hi = np.sort(edges, axis=1)
    key = lo_hi[:, 0].astype(np.int64) * n + lo_hi[:, 1]
    uniq, inverse, counts = np.unique(key, return_inverse=True, return_counts=True)
    rim = edges[counts[inverse] == 1]        # edges on the open border, in the direction their triangle runs
    if len(rim):
        back = co.copy()
        back[:, 1] = co[:, 1].max() + 0.03
        a, b = rim[:, 0], rim[:, 1]
        walls = np.concatenate([np.stack([b, a, a + n], axis=1), np.stack([b, a + n, b + n], axis=1)])
        co = np.vstack([co, back])
        tri = np.concatenate([tri, tri[:, ::-1] + n, walls])
    solid = mesh_from_arrays('VIEW_Head_scan_new', co, tri)
    solid.polygons.foreach_set('use_smooth', [True] * len(solid.polygons))

    tmp = bpy.data.objects.new('tmp_cut', solid.copy())
    context.scene.collection.objects.link(tmp)
    rm = tmp.modifiers.new('vox', 'REMESH')
    rm.mode = 'VOXEL'
    rm.voxel_size = VOXEL
    rm.use_smooth_shade = True
    dg = context.evaluated_depsgraph_get()
    dg.update()
    cut_me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    tmpdata = tmp.data
    bpy.data.objects.remove(tmp)
    bpy.data.meshes.remove(tmpdata)
    if len(cut_me.vertices) < 5000:
        bpy.data.meshes.remove(cut_me)
        bpy.data.meshes.remove(solid)
        raise ValueError('The scan could not be turned into a solid shape. It may be too small or in pieces. Nothing was changed.')

    previous = head.data
    for mat in previous.materials:
        solid.materials.append(mat)
    head.data = solid
    if head.get('scan_file'):                # replacing an earlier scan
        bpy.data.meshes.remove(previous)
    else:                                    # keep the measured head aside so it can come back
        head['measured_mesh_name'] = previous.name
        previous.name = MEASURED_MESH
        previous.use_fake_user = True
    solid.name = 'VIEW_Head_scan_mesh'
    old = cutter.data
    cutter.data = cut_me
    bpy.data.meshes.remove(old)
    cut_me.name = 'VIEW_Face_Cutter_mesh'
    head['scan_file'] = ob.get('source_file', '')
    head['scan_sig'] = json.dumps([ob.get('source_file', ''), ss.units] + [round(float(getattr(ss, k)), 2) for k in SCAN_KEYS])
    head['calibration_status'] = 'Replaced by a face scan loaded in the Face Fit sidebar.'
    scan_mesh = ob.data
    bpy.data.objects.remove(ob)
    if scan_mesh.users == 0:
        bpy.data.meshes.remove(scan_mesh)
    set_mode('SOLID')
    if custom_model() is not None:
        apply_model(context)
    return {'file': head['scan_file'], 'closed_by_viewer': bool(len(rim)), 'recess_vertices': int(len(cut_me.vertices))}


def remove_scan(context):
    """Cancels a scan being lined up, and puts the measured head back if a scan had replaced it."""
    ob = bpy.data.objects.get(SCAN)
    if ob:
        me = ob.data
        bpy.data.objects.remove(ob)
        if me.users == 0:
            bpy.data.meshes.remove(me)
    head = bpy.data.objects.get('VIEW_Head_and_Neck')
    if head and head.get('scan_file'):
        keep = bpy.data.meshes.get(MEASURED_MESH)
        if keep is None:
            raise ValueError('The measured head is missing from this file, so it cannot be put back.')
        scan_me = head.data
        head.data = keep
        keep.use_fake_user = False
        keep.name = head.get('measured_mesh_name', 'VIEW_Head_and_Neck_mesh')
        bpy.data.meshes.remove(scan_me)
        for k in ('scan_file', 'scan_sig', 'measured_mesh_name'):
            if k in head:
                del head[k]
        mobj, built = bpy.data.objects.get(MEAS_OBJ), built_measurements()
        typed = typed_measurements()
        for k, v in built.items():           # rebuild exactly the head that was there before the scan
            mobj[k] = float(v)
        try:
            resize_head(context)
        finally:
            for k, v in typed.items():
                mobj[k] = float(v)
        if custom_model() is not None:
            apply_model(context)
    set_mode('SOLID')


class FVScanSettings(bpy.types.PropertyGroup):
    units: bpy.props.EnumProperty(name='Units', items=[('AUTO', 'Automatic', 'Work the units out from the size of the scan'), ('MM', 'Millimetres', ''),
                                                       ('CM', 'Centimetres', ''), ('IN', 'Inches', ''), ('M', 'Metres', '')],
                                  default='AUTO', update=_scan_changed, description='What the numbers in the scan file mean')
    scale: bpy.props.FloatProperty(name='Size %', default=100.0, min=50.0, max=200.0, precision=1, step=10, update=_scan_changed,
                                   description='Fine size adjustment. Leave at 100 if the scan is true to size')
    side: bpy.props.FloatProperty(name='Left / right', default=0.0, min=-60.0, max=60.0, precision=0, step=100, update=_scan_changed, description='Moves the scan sideways, in mm')
    height: bpy.props.FloatProperty(name='Up / down', default=0.0, min=-80.0, max=80.0, precision=0, step=100, update=_scan_changed, description='Moves the scan up or down, in mm')
    depth: bpy.props.FloatProperty(name='Forward / back', default=0.0, min=-60.0, max=60.0, precision=0, step=100, update=_scan_changed, description='Moves the scan forward (positive) or back, in mm')
    tilt: bpy.props.FloatProperty(name='Tilt', default=0.0, min=-180.0, max=180.0, precision=0, step=100, update=_scan_changed, description='Nods the scan forward or back about its nose tip, in degrees')
    roll: bpy.props.FloatProperty(name='Roll', default=0.0, min=-180.0, max=180.0, precision=0, step=100, update=_scan_changed, description='Leans the scan toward one shoulder, in degrees')
    turn: bpy.props.FloatProperty(name='Turn', default=0.0, min=-180.0, max=180.0, precision=0, step=100, update=_scan_changed, description='Turns the scan left or right, in degrees')


class FV_OT_scan(bpy.types.Operator):
    bl_idname = 'faceviewer.scan'
    bl_label = 'Load a face scan'
    bl_description = 'Choose a 3D scan of the wearer\'s face (STL, OBJ, PLY, GLB or FBX), for example from a phone scanning app. You then line it up and use it instead of the ten measurements'
    bl_options = {'REGISTER', 'UNDO'}
    filepath: bpy.props.StringProperty(subtype='FILE_PATH')
    filter_glob: bpy.props.StringProperty(default=';'.join('*' + e for e in MODEL_FORMATS), options={'HIDDEN'})

    def invoke(self, context, event):
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def execute(self, context):
        ok, value = _busy(context, lambda: load_scan(context, bpy.path.abspath(self.filepath)))
        if not ok:
            self.report({'ERROR'}, value)
            return {'CANCELLED'}
        self.report({'INFO'}, 'Loaded %s, read as %s: %.0f x %.0f x %.0f mm. Line it up, then use it as the head.' % (
            value['file'], value['units'], value['width_mm'], value['height_mm'], value['depth_mm']))
        return {'FINISHED'}


class FV_OT_scanuse(bpy.types.Operator):
    bl_idname = 'faceviewer.scanuse'
    bl_label = 'Face scan'
    bl_description = 'Use: make the lined-up scan the head. Cancel: discard the scan being lined up. Back: remove the scan and return to the head built from your measurements'
    bl_options = {'REGISTER', 'UNDO'}
    action: bpy.props.StringProperty()

    def execute(self, context):
        if self.action == 'TURN':
            return {'CANCELLED'}
        work = (lambda: use_scan(context)) if self.action == 'USE' else (lambda: remove_scan(context))
        ok, value = _busy(context, work)
        if not ok:
            self.report({'ERROR'}, value)
            return {'CANCELLED'}
        self.report({'INFO'}, 'The scan is now the head.' if self.action == 'USE' else 'Back to the measured head.')
        return {'FINISHED'}


class FV_OT_scanturn(bpy.types.Operator):
    bl_idname = 'faceviewer.scanturn'
    bl_label = 'Quarter turn'
    bl_description = 'Turn the scan a quarter turn (90 degrees) this way. Use these if it came in lying down or facing the wrong way'
    bl_options = {'REGISTER', 'UNDO'}
    axis: bpy.props.StringProperty()

    def execute(self, context):
        ss = scan_settings()
        if bpy.data.objects.get(SCAN) is None or self.axis not in ('tilt', 'roll', 'turn'):
            return {'CANCELLED'}
        value = getattr(ss, self.axis) + 90.0
        setattr(ss, self.axis, value - 360.0 if value > 180.0 else value)
        return {'FINISHED'}


# ---- saved fits, fit summary --------------------------------------------------------------------------------
def presets():
    scene = bpy.data.scenes.get(SCENE)
    try:
        return json.loads(scene['fit_presets_json'])
    except Exception:
        return {}


def current_fit():
    """Every slider and option that makes up a fit, as plain data."""
    ctrl = bpy.data.objects['VIEW_FIT_CONTROL']
    ps, ms = print_settings(), model_settings()
    data = {'ctrl': {k: float(ctrl[k]) for k in DEFAULT_SLIDERS if k in ctrl},
            'print': {k: getattr(ps, k) for k in PRINT_OPTIONS + ('fit_contact', 'fit_margin', 'file_format')},
            'thumbs': {s: list(bpy.data.objects['VIEW_THUMB_%s_DRAG' % s].location) for s in ('Left', 'Right') if bpy.data.objects.get('VIEW_THUMB_%s_DRAG' % s)}}
    if custom_model() is not None:
        data['model'] = {k: float(getattr(ms, k)) for k in MODEL_KEYS}
    return data


def apply_fit(context, data):
    ctrl = bpy.data.objects['VIEW_FIT_CONTROL']
    ps, ms = print_settings(), model_settings()
    for k, v in data.get('ctrl', {}).items():
        if k in ctrl:
            ctrl[k] = float(v)
    for k, v in data.get('print', {}).items():
        try:
            setattr(ps, k, v)
        except (AttributeError, TypeError):
            pass
    for side, loc in data.get('thumbs', {}).items():
        drag = bpy.data.objects.get('VIEW_THUMB_%s_DRAG' % side)
        if drag:
            drag.location = loc
    if custom_model() is not None and 'model' in data:
        _cache['busy'] = True
        try:
            for k, v in data['model'].items():
                setattr(ms, k, float(v))
        finally:
            _cache['busy'] = False
        apply_model(context)
    ctrl.update_tag()
    context.view_layer.update()
    update_print_helpers(context)


def default_fit():
    ps = print_settings()
    rna = ps.bl_rna.properties
    return {'ctrl': dict(DEFAULT_SLIDERS), 'thumbs': {'Left': [0.0, 0.0, 0.0], 'Right': [0.0, 0.0, 0.0]},
            'print': {k: rna[k].default for k in PRINT_OPTIONS + ('fit_contact', 'fit_margin', 'file_format')}}


def export_summary(context):
    """Writes fit_summary.html: one printable page of the measurements and settings this mask was made from."""
    import html
    folder = export_folder()
    ctrl = bpy.data.objects['VIEW_FIT_CONTROL']
    ps, ms, own = print_settings(), model_settings(), custom_model()
    typed, model, est = typed_measurements(), model_measurements(), estimated_keys()
    scan = bpy.data.objects['VIEW_Head_and_Neck'].get('scan_file')

    def table(title, rows):
        body = ''.join('<tr><td>%s</td><td>%s</td></tr>' % (html.escape(str(a)), html.escape(str(b))) for a, b in rows)
        return '<h2>%s</h2><table>%s</table>' % (html.escape(title), body)

    parts = ['<!doctype html><html><head><meta charset="utf-8"><title>Fit summary</title><style>'
             'body{font-family:Arial,sans-serif;margin:24px;color:#111}h1{font-size:20px}h2{font-size:14px;margin:16px 0 4px}'
             'table{border-collapse:collapse;width:100%%;font-size:12px}td{border:1px solid #999;padding:3px 6px}td:first-child{width:45%%}'
             '.cols{column-count:2;column-gap:24px}section{break-inside:avoid}</style></head><body>'
             '<h1>Hand mask face fit %s: fit summary</h1><p>%s. File: %s</p><div class="cols">' % (VERSION, time.strftime('%d %B %Y %H:%M'), html.escape(os.path.basename(bpy.data.filepath)))]
    if scan:
        parts.append('<section>' + table('Head', [('Built from a face scan', scan)]) + '</section>')
    else:
        parts.append('<section>' + table('Measurements (mm): typed / on the model', [
            (label + (' (placeholder, not measured)' if key in est else ''), '%.1f / %s' % (typed.get(key, float('nan')), '%.1f' % model[key] if model.get(key) is not None else '-'))
            for key, label, _a, _b, _axis, _lim in MEASURES]) + '</section>')
    names = {'Wrap_mm': 'Wrap', 'Nest_mm': 'Toward face', 'Clearance_mm': 'Face / padding gap', 'Cut_smooth_mm': 'Cut smoothing', 'Wrist_trim_mm': 'Wrist trim'}
    if own is None:
        rows = [(names[k], '%.1f mm' % float(ctrl[k])) for k in names if k in ctrl]
        rows += [('Thumb offset, ' + s.lower(), ', '.join('%.1f' % (c * 1000) for c in bpy.data.objects['VIEW_THUMB_%s_DRAG' % s].location) + ' mm')
                 for s in ('Left', 'Right') if bpy.data.objects.get('VIEW_THUMB_%s_DRAG' % s)]
        parts.append('<section>' + table('Mask: the two hands', rows) + '</section>')
    else:
        rna = ms.bl_rna.properties
        rows = [('File', own.get('source_file', ''))] + [(rna[k].name, '%.1f' % getattr(ms, k)) for k in MODEL_KEYS]
        rows += [(names[k], '%.1f mm' % float(ctrl[k])) for k in ('Clearance_mm', 'Cut_smooth_mm') if k in ctrl]
        parts.append('<section>' + table('Mask: your own model', rows) + '</section>')
    rna = ps.bl_rna.properties
    rows = []
    for k in PRINT_OPTIONS + ('file_format',):
        v = getattr(ps, k)
        rows.append((rna[k].name, ('yes' if v else 'no') if isinstance(v, bool) else rna[k].enum_items[v].name if isinstance(v, str) else '%.1f' % v))
    parts.append('<section>' + table('Print options', rows) + '</section>')
    check = stored_check()
    if check and check.get('signature') == print_signature():
        info = check['info']
        rows = []
        for label, f in check['hands'].items():
            rows.append((label, '%.0f x %.0f x %.0f mm, %.0f cm3, %s, %s' % (
                f['width_mm'], f['height_mm'], f['depth_mm'], f['volume_cm3'], 'watertight' if f['open_edges'] == 0 else 'HAS HOLES',
                {'fits': 'fits the bed', 'turn': 'fits the bed if turned', 'big': 'too big for the bed'}.get(f.get('bed_fit'), ''))))
        for side, s in info.get('sight', {}).items():
            rows.append(('Sight, %s eye' % side.lower(), '%.0f%% of the view; straight ahead %s' % (s['clear_pct'], 'clear' if s['ahead'] else 'BLOCKED')))
        rows.append(('Estimated weight', '%.0f g in PLA at %.0f%% infill' % (info.get('mass_g', 0), info.get('infill', 0))))
        if 'nostril_clear_mm' in info:
            rows.append(('Nearest part to the nostrils', '%.0f mm' % info['nostril_clear_mm']))
        rows += [('Note', w) for w in info.get('balance', [])]
        parts.append('<section>' + table('Last print check (matches these settings)', rows) + '</section>')
    else:
        parts.append('<section><h2>Print check</h2><p>Not run for these settings. Click Check for printing, then export this page again.</p></section>')
    parts.append('</div></body></html>')
    path = os.path.join(folder, 'fit_summary.html')
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(''.join(parts))
    bpy.data.scenes[SCENE]['last_export'] = folder
    return path


_preset_items = []


def _preset_enum(self, context):
    _preset_items[:] = [(n, n, 'Saved fit') for n in sorted(presets())] or [('', '(none saved)', '')]
    return _preset_items


class FVUi(bpy.types.PropertyGroup):
    advanced: bpy.props.BoolProperty(name='Advanced settings', default=False,
                                     description='Show the fine controls: bridge, padding pockets, drain holes, slot positions, wall thickness, infill, file type, and more')
    preset_name: bpy.props.StringProperty(name='Name', default='My fit', description='Name to save the current sliders and options under')
    preset_pick: bpy.props.EnumProperty(name='Saved fits', items=_preset_enum, description='A fit you saved earlier')


class FV_OT_preset(bpy.types.Operator):
    bl_idname = 'faceviewer.preset'
    bl_label = 'Saved fits'
    bl_description = 'Save: keep every slider and print option under the name typed. Load: bring a saved fit back. Reset: put every slider and option back to how it started'
    bl_options = {'REGISTER', 'UNDO'}
    action: bpy.props.StringProperty()

    def execute(self, context):
        scene, ui = bpy.data.scenes[SCENE], context.scene.fv_ui
        saved = presets()
        if self.action == 'SAVE':
            name = ui.preset_name.strip()
            if not name:
                self.report({'ERROR'}, 'Type a name first.')
                return {'CANCELLED'}
            saved[name] = current_fit()
            scene['fit_presets_json'] = json.dumps(saved)
            self.report({'INFO'}, 'Saved "%s". Press Ctrl+S to keep it in the file.' % name)
        elif self.action == 'RESET':
            apply_fit(context, default_fit())
            self.report({'INFO'}, 'Sliders and options are back to how they started.')
        else:
            name = ui.preset_pick
            if name not in saved:
                self.report({'ERROR'}, 'No saved fit is selected.')
                return {'CANCELLED'}
            if self.action == 'LOAD':
                apply_fit(context, saved[name])
                self.report({'INFO'}, 'Loaded "%s".' % name)
            elif self.action == 'DELETE':
                del saved[name]
                scene['fit_presets_json'] = json.dumps(saved)
        for area in (context.screen.areas if context.screen else []):
            area.tag_redraw()
        return {'FINISHED'}


class FV_OT_summary(bpy.types.Operator):
    bl_idname = 'faceviewer.summary'
    bl_label = 'Export fit summary'
    bl_description = 'Write a one-page sheet (fit_summary.html) of the measurements, sliders and print options this mask was made from. Open it in a browser to print it'

    def execute(self, context):
        ok, value = _busy(context, lambda: export_summary(context))
        if not ok:
            self.report({'ERROR'}, value)
            return {'CANCELLED'}
        self.report({'INFO'}, 'Wrote ' + value)
        _open_folder(os.path.dirname(value))
        return {'FINISHED'}


# ---- the sidebar ----------------------------------------------------------------------------------------------
def _ready(context):
    return context.scene.name == SCENE and len(hands()) == 2 and bpy.data.objects.get('VIEW_FIT_CONTROL') is not None


class FV_PT_panel(bpy.types.Panel):
    bl_label = 'Face fit viewer'
    bl_idname = 'FV_PT_panel'
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Face Fit'

    def draw(self, context):
        l = self.layout
        if context.scene.name != SCENE:
            l.label(text='This panel works in scene 06.')
            l.operator('faceviewer.go', icon='SCENE_DATA')
            return
        if not _ready(context):
            l.label(text='Viewer objects are missing.', icon='ERROR')
            return
        current = context.scene.get('viewer_mode', 'SOLID')
        col = l.column(align=True)
        for mode, name in MODES:
            col.operator('faceviewer.mode', text=name, depress=(mode == current)).mode = mode
        state = bool_state()
        l.operator('faceviewer.boolean', text='Boolean cut preview: ' + ('ON' if state else 'OFF'), depress=state)
        guides = bpy.data.collections.get('VIEW_Landmarks')
        l.operator('faceviewer.guides', text='Show / hide measurement points', depress=bool(guides and not guides.hide_viewport))
        named = named_objects()
        l.operator('faceviewer.names', text='Show / hide point names', depress=bool(named and named[0].show_name))
        l.prop(context.scene.fv_ui, 'advanced')


class _FVSub:
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = 'Face Fit'
    bl_parent_id = 'FV_PT_panel'

    @classmethod
    def poll(cls, context):
        return _ready(context)


class FV_PT_model(_FVSub, bpy.types.Panel):
    bl_label = 'Mask model'
    bl_idname = 'FV_PT_model'

    def draw(self, context):
        box = self.layout
        own, ms = custom_model(), model_settings()
        if own is None:
            box.label(text='The two hands')
            box.operator('faceviewer.replace', text='Replace with new model', icon='IMPORT')
        elif ms is not None:
            box.label(text='Your own: ' + str(own.get('source_file', ''))[:22])
            box.prop(ms, 'units')
            if ms.units == 'AUTO':
                box.label(text='Read as ' + str(own.get('units', '')) + '.')
            col = box.column(align=True)
            col.prop(ms, 'size')
            col.prop(ms, 'side', slider=True)
            col.prop(ms, 'height', slider=True)
            col.prop(ms, 'toward', slider=True)
            col = box.column(align=True)
            col.prop(ms, 'tilt', slider=True)
            col.prop(ms, 'roll', slider=True)
            col.prop(ms, 'turn', slider=True)
            row = box.row(align=True)
            for axis, text in (('tilt', 'Tilt 90'), ('roll', 'Roll 90'), ('turn', 'Turn 90')):
                row.operator('faceviewer.modelturn', text=text).axis = axis
            row = box.row(align=True)
            row.operator('faceviewer.modelfit', text='Centre').action = 'CENTRE'
            row.operator('faceviewer.modelfit', text='Size to face').action = 'SIZE'
            if not context.scene.get('custom_touching', True):
                box.label(text='Model misses the face.', icon='ERROR')
            if not own.get('closed', True):
                box.label(text='Not a closed solid.', icon='ERROR')
                box.label(text='It may not print.')
            box.operator('faceviewer.replace', text='Replace with new model', icon='IMPORT')
            box.operator('faceviewer.hands', text='Back to the hands', icon='LOOP_BACK')


class FV_PT_fit(_FVSub, bpy.types.Panel):
    bl_label = 'Fit - millimetres'
    bl_idname = 'FV_PT_fit'

    def draw(self, context):
        box = self.layout
        ctrl, own, state = bpy.data.objects['VIEW_FIT_CONTROL'], custom_model(), bool_state()
        if own is None:
            box.prop(ctrl, '["Wrap_mm"]', text='Wrap', slider=True)
            box.prop(ctrl, '["Nest_mm"]', text='Toward face', slider=True)
        box.prop(ctrl, '["Clearance_mm"]', text='Face / padding gap', slider=True)
        box.label(text='Gap is per surface.')
        box.label(text='It does not move the %s.' % ('hands' if own is None else 'model'))
        if 'Cut_smooth_mm' in ctrl:
            box.prop(ctrl, '["Cut_smooth_mm"]', text='Cut smoothing', slider=True)
        if state:
            box.label(text='Cut is ON: sliders are slow.', icon='INFO')


class FV_PT_wrist(_FVSub, bpy.types.Panel):
    bl_label = 'Wrist - millimetres'
    bl_idname = 'FV_PT_wrist'

    @classmethod
    def poll(cls, context):
        return _ready(context) and custom_model() is None and 'Wrist_trim_mm' in bpy.data.objects['VIEW_FIT_CONTROL']

    def draw(self, context):
        box = self.layout
        ctrl = bpy.data.objects['VIEW_FIT_CONTROL']
        box.prop(ctrl, '["Wrist_trim_mm"]', text='Wrist trim', slider=True)
        row = box.row(align=True)
        row.operator('faceviewer.wrist', text='No wrist').full = True
        row.operator('faceviewer.wrist', text='Full wrist').full = False
        box.label(text='Cut is square to each wrist.')
        if ctrl['Wrist_trim_mm'] > 0.05:
            box.label(text='Trim is ON: sliders are slow.', icon='INFO')


class FV_PT_meas(_FVSub, bpy.types.Panel):
    bl_label = 'Your face'
    bl_idname = 'FV_PT_meas'

    def draw(self, context):
        box = self.layout
        draw_face_panel(box, context)


def draw_face_panel(box, context):
    head = bpy.data.objects.get('VIEW_Head_and_Neck')
    scan, ss = bpy.data.objects.get(SCAN), scan_settings()
    if scan is not None and ss is not None:      # a scan is being lined up
        box.label(text='Scan: ' + str(scan.get('source_file', ''))[:24])
        box.label(text='Line its eyes up with the')
        box.label(text='two eye points, nose on nose.')
        col = box.column(align=True)
        col.prop(ss, 'units')
        col.prop(ss, 'scale')
        col = box.column(align=True)
        col.prop(ss, 'side', slider=True)
        col.prop(ss, 'height', slider=True)
        col.prop(ss, 'depth', slider=True)
        col = box.column(align=True)
        col.prop(ss, 'tilt', slider=True)
        col.prop(ss, 'roll', slider=True)
        col.prop(ss, 'turn', slider=True)
        row = box.row(align=True)
        for axis, text in (('tilt', 'Tilt 90'), ('roll', 'Roll 90'), ('turn', 'Turn 90')):
            row.operator('faceviewer.scanturn', text=text).axis = axis
        box.operator('faceviewer.scanuse', text='Use this scan as the head', icon='CHECKMARK').action = 'USE'
        box.operator('faceviewer.scanuse', text='Cancel', icon='X').action = 'CANCEL'
        return
    if head and head.get('scan_file'):           # a scan is the head
        box.label(text='Head: your face scan', icon='CHECKMARK')
        box.label(text=str(head['scan_file'])[:30])
        box.label(text='Measurements are not used.')
        box.operator('faceviewer.scan', text='Load a different scan', icon='IMPORT')
        box.operator('faceviewer.scanuse', text='Back to measured head', icon='LOOP_BACK').action = 'BACK'
        box.label(text='Ctrl+S keeps the scan.')
        return
    box.operator('faceviewer.scan', text='Use a face scan instead', icon='IMPORT')
    mobj = bpy.data.objects.get(MEAS_OBJ)
    if not mobj:
        box.label(text='Measurement boxes are missing.', icon='ERROR')
        return
    box.label(text='Measurements - millimetres')
    model = model_measurements()
    col = box.column(align=True)
    split = col.split(factor=0.50)
    split.label(text='')
    right = split.split(factor=0.60)
    right.label(text='You')
    right.label(text='Model')
    est = estimated_keys()
    for key, label, _a, _b, _axis, _lim in MEASURES:
        split = col.split(factor=0.50)
        split.label(text=label + (' *' if key in est else ''))
        right = split.split(factor=0.60)
        right.prop(mobj, '["%s"]' % key, text='')
        right.label(text='%.1f' % model[key] if model.get(key) is not None else '-')
    if est:
        box.label(text='* placeholder: not measured yet')
    box.operator('faceviewer.resize', text='Resize head to these numbers', icon='FILE_REFRESH')
    if in_sync():
        box.label(text='Head matches these numbers.', icon='CHECKMARK')
    else:
        box.label(text='Numbers changed: press Resize.', icon='ERROR')
        box.operator('faceviewer.revert', text='Put the numbers back')
    box.label(text='After a resize, Ctrl+S keeps it.')


class FV_PT_options(_FVSub, bpy.types.Panel):
    bl_label = 'Print options'
    bl_idname = 'FV_PT_options'

    def draw(self, context):
        box = self.layout
        ps, own, adv = context.scene.fv_print, custom_model(), context.scene.fv_ui.advanced
        col = box.column(align=True)
        if own is None:
            col.prop(ps, 'join')
            if ps.join:
                if adv:
                    col.prop(ps, 'join_overlap', slider=True)
                    col.prop(ps, 'brace')
                    if ps.brace:
                        col.prop(ps, 'brace_size', slider=True)
                        col.prop(ps, 'brace_up', slider=True)
                        col.prop(ps, 'brace_back', slider=True)
        col = box.column(align=True)
        col.label(text='Side strap fixing')
        row = col.row(align=True)
        row.prop(ps, 'strap_style', expand=True)
        col.prop(ps, 'strap', text='Cut it' if not ps.strap else 'Cut it (on)')
        if ps.strap:
            if ps.strap_style == 'CORD':
                col.prop(ps, 'cord_hole', slider=True)
            col.prop(ps, 'strap_depth', slider=True)
            col.label(text='Depth 0 = right through' if ps.strap_depth < 0.05 else 'Blind pocket, from the back', icon='INFO')
            col.label(text='Position (both sides move together)')
            col.prop(ps, 'strap_inset', slider=True)
            col.prop(ps, 'strap_height', slider=True)
        col.prop(ps, 'strap_top')
        if ps.strap_top and adv:
            col.prop(ps, 'strap_top_x', slider=True)
            col.prop(ps, 'strap_top_inset', slider=True)
        col = box.column(align=True)
        col.prop(ps, 'eye')
        if ps.eye:
            col.prop(ps, 'eye_width', slider=True)
            col.prop(ps, 'eye_height', slider=True)
            col.prop(ps, 'eye_up', slider=True)
        col.prop(ps, 'eye_spacing', slider=True)
        col = box.column(align=True)
        col.prop(ps, 'nostril_gap', slider=True)
        if adv:
            col = box.column(align=True)
            col.prop(ps, 'pads')
            if ps.pads:
                col.prop(ps, 'pad_size', slider=True)
                col.prop(ps, 'pad_depth', slider=True)
                col.prop(ps, 'pad_brow_up', slider=True)
                col.prop(ps, 'pad_cheek_x', slider=True)
                col.prop(ps, 'pad_cheek_down', slider=True)
        col = box.column(align=True)
        col.prop(ps, 'shell')
        if ps.shell and adv:
            col.prop(ps, 'shell_wall', slider=True)
            col.prop(ps, 'drain')
            if ps.drain:
                col.prop(ps, 'drain_size', slider=True)
        box.label(text='Orange shapes preview these.')


class FV_PT_export(_FVSub, bpy.types.Panel):
    bl_label = 'Check and export'
    bl_idname = 'FV_PT_export'

    def draw(self, context):
        box = self.layout
        ps, adv = context.scene.fv_print, context.scene.fv_ui.advanced
        col = box.column(align=True)
        col.prop(ps, 'bed', text='')
        if ps.bed == 'CUSTOM':
            col.prop(ps, 'bed_x')
            col.prop(ps, 'bed_y')
            col.prop(ps, 'bed_z')
        if adv:
            col = box.column(align=True)
            col.prop(ps, 'infill', slider=True)
            col.prop(ps, 'orient', text='')
            col.prop(ps, 'file_format', text='')
        box.operator('faceviewer.walls', text='Check for printing', icon='VIEWZOOM')
        check = stored_check()
        if check:
            if check.get('signature') != print_signature():
                box.label(text='Settings changed: check again.', icon='ERROR')
            for side, f in check['hands'].items():
                good = f['open_edges'] == 0 and f['pieces_kept'] == 1
                box.label(text='%s: %s' % (side, 'watertight, one piece' if good else
                                           ('HAS HOLES' if f['open_edges'] else '%d pieces' % f['pieces_kept'])),
                          icon='CHECKMARK' if good else 'ERROR')
                if 'solid_cm3' in f:
                    box.label(text='   shell %.0f cm3, about %.0f g' % (f['volume_cm3'], f.get('mass_g', f['volume_cm3'] * 1.24)))
                else:
                    box.label(text='   %.0f cm3, about %.0f g' % (f['volume_cm3'], f.get('mass_g', f['volume_cm3'] * 1.24)))
                box.label(text='   under %.1f mm: %.0f cm2' % (check['limits'][1], f['thin_cm2'][1]))
                fit = f.get('bed_fit')
                if fit:
                    box.label(text='   bed: ' + {'fits': 'fits', 'turn': 'fits if turned', 'big': 'TOO BIG'}[fit], icon='CHECKMARK' if fit == 'fits' else 'ERROR')
            info = check.get('info', {})
            if info.get('overlap_cm3', 0.0) > OVERLAP_LIMIT_CM3:
                box.label(text='Hands overlap %.1f cm3%s' % (info['overlap_cm3'], ': trimmed' if info.get('overlap_trimmed') else ''),
                          icon='INFO' if info.get('overlap_trimmed') or info.get('join') else 'ERROR')
            elif not info.get('custom'):
                box.label(text='Hands do not collide.', icon='CHECKMARK')
            if 'nostril_clear_mm' in info:
                near = info['nostril_clear_mm'] < NOSTRIL_WARN_MM
                box.label(text='Nostrils: %.0f mm clear' % info['nostril_clear_mm'], icon='ERROR' if near else 'CHECKMARK')
            sight = info.get('sight', {})
            if sight:
                ahead = any(s['ahead'] for s in sight.values())
                box.label(text='Sight: ' + '  '.join('%s %.0f%%' % (side[0], s['clear_pct']) for side, s in sight.items()), icon='CHECKMARK' if ahead else 'ERROR')
                box.label(text='   straight ahead: ' + ('clear' if ahead else 'BLOCKED'))
            for note in info.get('balance', []):
                box.label(text=note, icon='ERROR')
            thin = bpy.data.objects.get(THIN_OBJ)
            if thin:
                box.operator('faceviewer.thin', text='Show / hide thin areas (red)', depress=not thin.hide_viewport)
        box.operator('faceviewer.export', text='Export for printing', icon='EXPORT')
        col = box.column(align=True)
        col.label(text='Fit test:')
        col.operator('faceviewer.cards', text='Export profile cards', icon='EXPORT')
        col.prop(ps, 'fit_contact')
        if ps.fit_contact:
            col.prop(ps, 'fit_margin', slider=True)
        box.operator('faceviewer.fittest', text='Export fit-test shell', icon='EXPORT')
        try:
            ft = json.loads(context.scene.get('last_fit_test', ''))
            box.label(text='   test: %.0f cm3, %d piece%s' % (ft['volume_cm3'], ft['pieces_kept'], '' if ft['pieces_kept'] == 1 else 's'),
                      icon='CHECKMARK' if ft['pieces_kept'] == 1 else 'ERROR')
        except (ValueError, KeyError, TypeError):
            pass
        box.operator('faceviewer.summary', text='Export fit summary', icon='TEXT')
        last = context.scene.get('last_export')
        if last:
            box.label(text='Last: ' + os.path.basename(last))
        box.label(text='Files go in print_export.')


class FV_PT_presets(_FVSub, bpy.types.Panel):
    bl_label = 'Saved fits'
    bl_idname = 'FV_PT_presets'
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        box = self.layout
        ui = context.scene.fv_ui
        row = box.row(align=True)
        row.prop(ui, 'preset_name', text='')
        row.operator('faceviewer.preset', text='Save').action = 'SAVE'
        if presets():
            box.prop(ui, 'preset_pick', text='')
            row = box.row(align=True)
            row.operator('faceviewer.preset', text='Load').action = 'LOAD'
            row.operator('faceviewer.preset', text='Delete').action = 'DELETE'
        box.operator('faceviewer.preset', text='Reset all sliders', icon='LOOP_BACK').action = 'RESET'
        box.label(text='Ctrl+S keeps saved fits.')


class FV_PT_dims(_FVSub, bpy.types.Panel):
    bl_label = 'Dimensions - millimetres'
    bl_idname = 'FV_PT_dims'
    bl_options = {'DEFAULT_CLOSED'}

    def draw(self, context):
        box = self.layout
        own, state = custom_model(), bool_state()
        shown = mask_parts()
        if any(o.hide_viewport for o in shown):
            box.label(text='Show the %s to read the size.' % ('hands' if own is None else 'model'))
        else:
            values = hand_dimensions(context)
            for side in (('Left', 'Right', 'Pair') if own is None else ('Model',)):
                v = values[side]
                box.label(text='%s:  W %.1f   H %.1f   D %.1f' % (side, v['width'], v['height'], v['depth']))
            box.label(text='Measured ' + ('with the cut.' if state else 'before the cut.'))
            box.label(text='Left = wearer\'s left.')
        box.operator('faceviewer.bounds', text='Show / hide dimension boxes', depress=shown[0].show_bounds)


class FV_PT_thumbs(_FVSub, bpy.types.Panel):
    bl_label = 'Thumb offsets'
    bl_idname = 'FV_PT_thumbs'
    bl_options = {'DEFAULT_CLOSED'}

    @classmethod
    def poll(cls, context):
        return _ready(context) and custom_model() is None and context.scene.fv_ui.advanced

    def draw(self, context):
        for side in ('Left', 'Right'):
            drag = bpy.data.objects.get('VIEW_THUMB_%s_DRAG' % side)
            if drag:
                self.layout.prop(drag, 'location', text=side)


PANELS = [FV_PT_panel, FV_PT_model, FV_PT_fit, FV_PT_wrist, FV_PT_meas, FV_PT_options, FV_PT_export, FV_PT_presets, FV_PT_dims, FV_PT_thumbs]
CLASSES = [FVPrintSettings, FVModelSettings, FVScanSettings, FVUi, FV_OT_scan, FV_OT_scanuse, FV_OT_scanturn, FV_OT_replace, FV_OT_hands, FV_OT_modelturn, FV_OT_modelfit, FV_OT_preset, FV_OT_summary, FV_OT_mode, FV_OT_boolean, FV_OT_guides, FV_OT_names, FV_OT_bounds, FV_OT_wrist, FV_OT_walls, FV_OT_thin, FV_OT_export, FV_OT_fittest, FV_OT_cards, FV_OT_resize, FV_OT_revert, FV_OT_go] + PANELS


def register():
    for cls in reversed(CLASSES):            # child panels must go before their parent
        old = getattr(bpy.types, cls.__name__, None)
        if old:
            bpy.utils.unregister_class(old)
    for cls in CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.Scene.fv_print = bpy.props.PointerProperty(type=FVPrintSettings)
    bpy.types.Scene.fv_model = bpy.props.PointerProperty(type=FVModelSettings)
    bpy.types.Scene.fv_ui = bpy.props.PointerProperty(type=FVUi)
    bpy.types.Scene.fv_scan = bpy.props.PointerProperty(type=FVScanSettings)


def _startup():
    """Open on scene 06 with the sidebar showing, plain solid shading, and the model framed."""
    try:
        sc = bpy.data.scenes.get(SCENE)
        wm = bpy.context.window_manager
        for win in (wm.windows if wm else []):
            if sc:
                win.scene = sc
            for area in win.screen.areas:
                if area.type != 'VIEW_3D':
                    continue
                space = area.spaces.active
                space.show_region_ui = True
                space.shading.type = 'SOLID'
                space.shading.color_type = 'MATERIAL'
                space.shading.light = 'STUDIO'
                r3d = space.region_3d
                if r3d:   # three-quarter view of the face, close in
                    r3d.view_perspective = 'ORTHO'
                    r3d.view_location = Vector((0.0, -0.10, 1.535))
                    r3d.view_distance = 0.48
                    r3d.view_rotation = Euler((math.radians(82), 0.0, math.radians(32))).to_quaternion()
                for region in area.regions:
                    if region.type == 'UI':
                        try:
                            region.active_panel_category = 'Face Fit'
                        except Exception:
                            pass
                area.tag_redraw()
        update_print_helpers()
    except Exception as exc:  # never block Blender from opening
        print('Face fit viewer start-up note:', exc)
    return None


register()
if not bpy.app.background:
    bpy.app.timers.register(_startup, first_interval=0.5)
