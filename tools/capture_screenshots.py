"""Captures the documentation screenshots from the running viewer, then quits without saving.

Usage (opens a Blender window for about two minutes; do not touch it):
  blender viewer/hand_mask_face_fit.blend --python viewer/fit_viewer_panel.py --python tools/capture_screenshots.py -- <output folder> <version>

Every image is a capture of the real Blender window. Record each run in docs/visual-assets.md.
"""
import math
import os
import sys
import bpy
from mathutils import Euler, Vector

args = sys.argv[sys.argv.index('--') + 1:]
OUT, VERSION = args[0], args[1]
os.makedirs(OUT, exist_ok=True)
ctrl = bpy.data.objects['VIEW_FIT_CONTROL']
mobj = bpy.data.objects['VIEW_MEASUREMENTS']


def view(rx, rz, dist=0.48, loc=(0.0, -0.10, 1.535)):
    for area in bpy.context.window_manager.windows[0].screen.areas:
        if area.type == 'VIEW_3D':
            r3d = area.spaces.active.region_3d
            r3d.view_perspective = 'ORTHO'
            r3d.view_location = Vector(loc)
            r3d.view_distance = dist
            r3d.view_rotation = Euler((math.radians(rx), 0.0, math.radians(rz))).to_quaternion()
            area.tag_redraw()


def scroll_sidebar(amount):
    win = bpy.context.window_manager.windows[0]
    for area in win.screen.areas:
        if area.type == 'VIEW_3D':
            for region in area.regions:
                if region.type == 'UI':
                    with bpy.context.temp_override(window=win, area=area, region=region):
                        for _ in range(abs(amount)):   # each call moves the sidebar one small step; negative = back up
                            if amount > 0:
                                bpy.ops.view2d.scroll_down(deltay=-400)
                            else:
                                bpy.ops.view2d.scroll_up(deltay=400)
            area.tag_redraw()


def setv(**kw):
    for k, v in kw.items():
        ctrl[k] = float(v)
    ctrl.update_tag()
    for area in bpy.context.window_manager.windows[0].screen.areas:
        area.tag_redraw()   # without this the window is not redrawn and the capture shows the old state


def names(state):
    coll = bpy.data.collections['VIEW_Landmarks']
    for o in coll.objects:
        o.show_name = state


def s_open():
    view(82, 32)


def s_points():
    bpy.ops.faceviewer.mode(mode='MEASURE'); names(True); view(84, 28, 0.36, (0.0, -0.10, 1.55))


def s_face_ghost():
    names(False); bpy.ops.faceviewer.mode(mode='FACE_GHOST'); view(82, 32)


def s_hands_ghost():
    bpy.ops.faceviewer.mode(mode='HANDS_GHOST'); view(82, 32)


def s_cut():
    bpy.ops.faceviewer.mode(mode='CUT'); view(80, 205, 0.40, (0.0, -0.12, 1.57))


def s_smooth():
    setv(Cut_smooth_mm=6)


def s_nowrist():
    bpy.ops.faceviewer.wrist(full=True); view(118, 20, 0.44, (0.0, -0.12, 1.56))


def s_reset():
    setv(Cut_smooth_mm=0, Wrist_trim_mm=0)
    bpy.ops.faceviewer.mode(mode='MEASURE'); scroll_sidebar(14)


def s_sidebar():
    view(84, 28, 0.36, (0.0, -0.10, 1.55))


def s_changed():
    mobj['Head_width_mm'] = float(mobj['Head_width_mm']) + 8.0
    for area in bpy.context.window_manager.windows[0].screen.areas:
        area.tag_redraw()


def s_print_scroll():
    scroll_sidebar(9)                   # move the sidebar on to the Print box


def s_print_options():
    bpy.ops.faceviewer.revert()
    ps = bpy.context.scene.fv_print
    ps.join = True
    ps.strap = True
    ps.nostril_gap = 12.0
    setv(Cut_smooth_mm=6, Wrist_trim_mm=41)
    bpy.ops.faceviewer.mode(mode='HANDS_GHOST')
    view(80, 18, 0.46, (0.0, -0.11, 1.56))


def s_print_check():
    bpy.ops.faceviewer.walls()          # the real print check: builds the joined mask, fills the Print box, draws the red markers
    bpy.ops.faceviewer.mode(mode='PRINT')
    view(80, 18, 0.46, (0.0, -0.11, 1.56))


def s_print_back():
    view(80, 205, 0.42, (0.0, -0.12, 1.57))


def s_fit_options():
    ps = bpy.context.scene.fv_print
    ps.join = ps.strap = False
    ps.nostril_gap = 0.0
    ps.fit_contact = True
    bpy.ops.faceviewer.mode(mode='SOLID')
    bpy.ops.faceviewer.fittest()        # the real export, so the Print box shows its result line
    scroll_sidebar(5)
    view(82, 32)


def s_own_model():
    bpy.context.scene.fv_print.fit_contact = False
    sample = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'samples', 'sample_mask_blank.stl')
    bpy.ops.faceviewer.replace(filepath=sample)      # the real import, sizing, centring and seating
    bpy.ops.faceviewer.boolean()
    scroll_sidebar(-40)
    view(80, 40, 0.50, (0.0, -0.10, 1.53))


def s_own_model_cut():
    bpy.ops.faceviewer.mode(mode='CUT')
    view(80, 205, 0.42, (0.0, -0.12, 1.53))


def s_hands_back():
    bpy.ops.faceviewer.hands()
    bpy.ops.faceviewer.mode(mode='SOLID')


def s_sections():
    bpy.ops.faceviewer.preset(action='RESET')
    bpy.context.scene.fv_ui.advanced = True
    bpy.ops.faceviewer.mode(mode='SOLID')
    scroll_sidebar(-60)
    view(82, 32)


def s_eye_options():
    ps = bpy.context.scene.fv_print
    ps.eye, ps.eye_width, ps.eye_height = True, 70.0, 20.0
    ps.strap = ps.strap_top = ps.pads = True
    setv(Wrap_mm=15)
    bpy.ops.faceviewer.mode(mode='HANDS_GHOST')
    scroll_sidebar(SCROLL_OPTIONS)
    view(84, 14, 0.44, (0.0, -0.11, 1.56))


def s_sight_check():
    ps = bpy.context.scene.fv_print
    ps.eye, ps.eye_width, ps.eye_height = True, 70.0, 20.0
    ps.strap = ps.strap_top = ps.pads = True
    bpy.context.scene.fv_ui.advanced = False
    bpy.ops.faceviewer.walls()          # the real print check, with the eye slit, slots and pockets cut
    bpy.ops.faceviewer.mode(mode='PRINT')
    scroll_sidebar(-60)
    scroll_sidebar(60)                  # to the end of the sidebar, where the check results are
    view(84, 14, 0.44, (0.0, -0.11, 1.56))


def s_scan_load():
    """Loads a stand-in scan: the front of the generic head, 6% bigger, nodded 8 degrees and moved away."""
    import math
    import tempfile
    import numpy as np
    from mathutils import Euler
    bpy.ops.faceviewer.preset(action='RESET')
    gen = bpy.data.meshes[NS['GENERIC']]
    co = np.empty(len(gen.vertices) * 3)
    gen.vertices.foreach_get('co', co)
    co = co.reshape(-1, 3)
    gen.calc_loop_triangles()
    tri = np.empty(len(gen.loop_triangles) * 3, dtype=np.int32)
    gen.loop_triangles.foreach_get('vertices', tri)
    tri = tri.reshape(-1, 3)
    tri = tri[(co[tri][:, :, 1] < -0.03).all(1) & (co[tri][:, :, 2] > 1.42).all(1)]
    tip = np.array(NS['nose_guide']())
    pts = ((co - tip) * 1.06) @ np.array(Euler((math.radians(8.0), 0, 0)).to_matrix()).T + np.array([0.31, -0.22, 0.4])
    rec = np.zeros(len(tri), dtype=[('n', '<f4', 3), ('v', '<f4', (3, 3)), ('a', '<u2')])
    rec['v'] = (pts[tri] * 1000.0).astype('<f4')
    path = os.path.join(tempfile.gettempdir(), 'stand_in_scan.stl')
    with open(path, 'wb') as fh:
        fh.write(b' ' * 80)
        fh.write(np.uint32(len(tri)).tobytes())
        fh.write(rec.tobytes())
    bpy.ops.faceviewer.scan(filepath=path)
    scroll_sidebar(-60)
    scroll_sidebar(SCROLL_FACE)
    view(86, 60, 0.40, (0.0, -0.10, 1.53))


def s_scan_use():
    bpy.context.scene.fv_scan.tilt = -8.0
    bpy.ops.faceviewer.scanuse(action='USE')
    view(82, 32)


def s_scan_back():
    bpy.ops.faceviewer.scanuse(action='BACK')
    bpy.ops.faceviewer.preset(action='RESET')
    bpy.context.scene.fv_ui.advanced = False


SCROLL_OPTIONS, SCROLL_EXPORT, SCROLL_FACE = 12, 30, 6
NS = {'__name__': 'panel_for_capture'}
import sys as _sys
_panel = [a for a in _sys.argv if a.endswith('fit_viewer_panel.py')]
if _panel:
    exec(compile(open(_panel[0], encoding='utf-8').read(), _panel[0], 'exec'), NS)

STEPS = [  # (set-up function, seconds to wait, screenshot name)
    (s_open, 3, 'viewer-both-opaque'), (s_points, 3, 'measurement-points'), (s_face_ghost, 3, 'transparent-face'),
    (s_hands_ghost, 3, 'transparent-hands'), (s_cut, 10, 'cut-only-from-behind'), (s_smooth, 14, 'cut-smoothing-6mm'),
    (s_nowrist, 16, 'no-wrist-from-below'), (s_reset, 6, None),
    (s_sidebar, 3, 'sidebar-measurements'), (s_changed, 3, 'sidebar-numbers-changed'),
    (s_print_scroll, 2, None), (s_print_options, 4, 'print-options'), (s_print_check, 6, 'print-result'),
    (s_print_back, 3, 'print-result-from-behind'), (s_fit_options, 4, 'fit-test-options'),
    (s_own_model, 5, 'own-model'), (s_own_model_cut, 4, 'own-model-recess'), (s_hands_back, 2, None),
    (s_sections, 3, 'sidebar-sections'), (s_eye_options, 4, 'eye-and-strap-options'), (s_sight_check, 6, 'sight-check'),
    (s_scan_load, 4, 'face-scan-lining-up'), (s_scan_use, 4, 'face-scan-as-head'), (s_scan_back, 3, None),
]
if len(args) > 2:   # optional: only capture the named screenshots (set-up steps without a name always run)
    STEPS = [s for s in STEPS if s[2] is None or s[2] in args[2:]]
state = {'i': 0, 'armed': False}


def tick():
    try:
        win = bpy.context.window_manager.windows[0]
        with bpy.context.temp_override(window=win):
            if state['i'] >= len(STEPS):
                bpy.ops.wm.quit_blender()
                return None
            setup, wait, name = STEPS[state['i']]
            if not state['armed']:
                setup()
                state['armed'] = True
                return float(wait)
            if name:
                bpy.ops.screen.screenshot(filepath=os.path.join(OUT, '%s-%s.png' % (name, VERSION)))
                print('captured', name)
            state['armed'] = False
            state['i'] += 1
            return 0.5
    except Exception as exc:
        print('CAPTURE ERROR', exc)
        bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(tick, first_interval=6.0)
