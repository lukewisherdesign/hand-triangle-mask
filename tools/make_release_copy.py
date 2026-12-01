"""Makes a shareable copy of a working viewer .blend. The input file is never saved.

Usage:
  blender -b <working.blend> --python tools/make_release_copy.py -- <out.blend> viewer/fit_viewer_panel.py viewer/START_HERE.md

What it changes in the copy:
- All ten measurements are set to the generic head's own values, so the head is the unmodified generic head
  and every measurement is starred as a placeholder until the new user types their own.
- Sliders go back to their defaults and the thumb handles are reset.
- Notes that hold the previous wearer's measurements are removed (text blocks, scene and object properties).
- The viewer panel and START HERE text blocks are refreshed from the files given.
- Only the viewer scene is kept: the working history (scenes 01-05, the imported source mesh and its notes) is purged.
- Provenance notes, past export paths and working remarks are stripped, and the copy is checked for any name,
  file path, tool project, e-mail, link or credit left in names and properties. It stops if one is found.
"""
import json
import os
import sys
import bpy
from mathutils import Vector

args = sys.argv[sys.argv.index('--') + 1:]
OUT, PANEL_PY, README = args[0], args[1], args[2]
DEFAULT_SLIDERS = {'Wrap_mm': 15.0, 'Nest_mm': 16.0, 'Clearance_mm': 5.0, 'Wrist_trim_mm': 0.0, 'Cut_smooth_mm': 0.0}
KEEP_TEXTS = {'fit_viewer_panel.py': PANEL_PY, 'START HERE - face fit viewer': README}

print('=== RELEASE COPY ===')
ns = {'__name__': 'panel'}
exec(compile(open(PANEL_PY, encoding='utf-8').read(), PANEL_PY, 'exec'), ns)
sc = bpy.data.scenes[ns['SCENE']]
assert bpy.context.scene == sc, 'file must open on scene 06'
ctrl = bpy.data.objects['VIEW_FIT_CONTROL']
mobj = bpy.data.objects[ns['MEAS_OBJ']]
head = bpy.data.objects['VIEW_Head_and_Neck']

# neutral measurements = the generic head's own
gp = {k: Vector(o['generic_location']) for k, o in ns['guide_objects']().items()}
base = {k: round(v, 1) for k, v in ns['measure_points'](gp).items()}
for key, value in base.items():
    mobj[key] = float(value)
mobj['estimates_json'] = json.dumps(base)
for key, value in DEFAULT_SLIDERS.items():
    ctrl[key] = value
for side in ('Left', 'Right'):
    bpy.data.objects['VIEW_THUMB_%s_DRAG' % side].location = (0.0, 0.0, 0.0)

# the owner's print, model, scan and sidebar choices (join, strap holes, bed...) go back to the panel's defaults.
# Set one by one so each option's update rebuilds or hides its preview helpers.
if not hasattr(sc, 'fv_print'):
    ns['register']()
reset = []
for group in ('fv_print', 'fv_model', 'fv_scan', 'fv_ui'):
    g = getattr(sc, group)
    for p in g.bl_rna.properties:
        name = p.identifier
        if name in ('rna_type', 'name') or p.is_readonly:
            continue
        default = p.default_array[:] if getattr(p, 'is_array', False) else getattr(p, 'default', None)
        if default is None:
            continue
        current = tuple(getattr(g, name)) if getattr(p, 'is_array', False) else getattr(g, name)
        if current != (tuple(default) if getattr(p, 'is_array', False) else default):
            setattr(g, name, default)
            reset.append('%s.%s' % (group, name))
print('reset %d options to defaults' % len(reset), reset)
ctrl.update_tag()
bpy.context.view_layer.update()
info = ns['resize_head'](bpy.context)
print('neutral measurements', base)
print('ratios (should all be about 1)', {k: round(v, 3) for k, v in info['ratio'].items()})
assert all(abs(v - 1.0) < 0.01 for v in info['ratio'].values())
assert ns['in_sync']()

# a face scan is personal data: it must never be in the release
if head.get('scan_file') or bpy.data.objects.get(ns['SCAN']):
    print('removing the face scan')
ns['remove_scan'](bpy.context)
assert not head.get('scan_file') and not [m for m in bpy.data.meshes if 'scan' in m.name.lower()]
if 'fit_presets_json' in sc:
    del sc['fit_presets_json']

# a model the owner loaded in place of the hands is theirs, not part of the release
if bpy.data.objects.get(ns['CUSTOM']):
    print('removing the loaded model', bpy.data.objects[ns['CUSTOM']].get('source_file', ''))
ns['restore_hands'](bpy.context)
assert not [o for o in bpy.data.objects if 'Custom' in o.name]

# plain starting view
ns['set_mode']('SOLID')
ns['set_bool'](False)
for o in ns['named_objects']():
    o.show_name = False
for o in ns['hands']():
    o.show_bounds = False

# remove the previous wearer's notes
for t in list(bpy.data.texts):
    if t.name not in KEEP_TEXTS:
        print('removing text block', t.name)
        bpy.data.texts.remove(t)
for name, path in KEEP_TEXTS.items():
    t = bpy.data.texts.get(name) or bpy.data.texts.new(name)
    t.clear()
    t.write(open(path, encoding='utf-8').read())
    t.filepath = ''
removed = []
for s in bpy.data.scenes:
    for k in [k for k in s.keys() if k.startswith('afit_') and k.endswith('_mm')]:
        del s[k]
        removed.append(s.name + ':' + k)
for o in bpy.data.objects:
    for k in ('review_note',):
        if k in o:
            del o[k]
            removed.append(o.name + ':' + k)
print('removed %d properties' % len(removed))
left = [(s.name, k) for s in bpy.data.scenes for k in s.keys() if '_mm' in k]
assert not left, left

# working history: scenes 01-05 hold the imported source mesh, its import notes and older versions of the hands.
# Only the viewer scene ships; everything that was used only by the other scenes is purged with them.
for s in list(bpy.data.scenes):
    if s != sc:
        print('removing scene', s.name)
        bpy.data.scenes.remove(s)
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)

# window layout: Blender saves every workspace with the file, including file browsers that remember the
# folder they were last opened in (and stale bytes of older paths). Keep only the workspace the viewer uses.
keep_ws = {w.workspace for wm in bpy.data.window_managers for w in wm.windows if w.workspace}
try:
    bpy.data.batch_remove([ws for ws in bpy.data.workspaces if ws not in keep_ws])
except Exception as exc:     # some Blender versions refuse; the file browsers are then wiped below instead
    print('workspaces not removed:', exc)
for screen in bpy.data.screens:
    for area in screen.areas:
        for space in area.spaces:
            if space.type == 'FILE_BROWSER' and space.params:
                space.params.directory = b'/' * 1000      # overwrite the whole buffer, then empty it
                space.params.directory = b''
bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
print('workspaces kept', [w.name for w in bpy.data.workspaces])

# provenance and local notes: where a mesh came from, file paths of past exports, working remarks
PROVENANCE_KEYS = {'source', 'source_file', 'source_dimensions_mm', 'status', 'change', 'seam', 'review_note', 'afit_head', 'last_export', 'last_fit_test', 'custom_touching'}
BANNED = ['afit', '3mf version', 'sldprt', 'solidworks', ':\\', '\\users', '/users/', '/home/', 'downloads', '@', 'http',
          'copyright', '©', 'author', 'licen', 'artist', 'owner', 'credit']
# words that must never ship but should not be published either (names, tools, places): one per line in
# tools/private_terms.txt, which .gitignore keeps out of Git
_terms = os.path.join(os.path.dirname(os.path.abspath(PANEL_PY)), '..', 'tools', 'private_terms.txt')
if os.path.exists(_terms):
    BANNED += [w.strip().lower() for w in open(_terms, encoding='utf-8') if w.strip() and not w.startswith('#')]
print('checking for %d banned words' % len(BANNED))
id_colls = [getattr(bpy.data, a) for a in ('scenes', 'objects', 'meshes', 'materials', 'collections', 'cameras',
                                            'images', 'node_groups', 'worlds', 'shape_keys', 'texts')]
stripped = []
for coll in id_colls:
    for idb in coll:
        for k in [k for k in idb.keys() if k in PROVENANCE_KEYS]:
            del idb[k]
            stripped.append(idb.name + ':' + k)
print('stripped %d provenance properties' % len(stripped), stripped)
for o in bpy.data.objects:
    for c in o.constraints:
        if hasattr(c, 'target') and c.target and c.target.name.startswith('AFIT_'):
            print('note: constraint target', o.name, c.target.name)
for coll in id_colls:
    for idb in coll:
        if idb.name.startswith('AFIT_'):
            idb.name = 'BASE_' + idb.name[5:]

# nothing left that names a person, a place on disk, a tool's project or a credit
problems = []
for coll in id_colls:
    for idb in coll:
        if any(b in idb.name.lower() for b in BANNED):
            problems.append(('name', idb.name))
        for k in idb.keys():
            v = idb[k]
            if isinstance(v, str) and any(b in v.lower() for b in BANNED):
                problems.append((idb.name, k, v[:80]))
        if getattr(idb, 'filepath', ''):
            problems.append((idb.name, 'filepath', idb.filepath))
assert not problems, problems
print('scenes left', [s.name for s in bpy.data.scenes])
print('objects left', len(bpy.data.objects), sorted(o.name for o in bpy.data.objects if not o.name.startswith('VIEW_')))

for wm in bpy.data.window_managers:
    for w in wm.windows:
        w.scene = sc
bpy.ops.wm.save_as_mainfile(filepath=OUT, copy=True, compress=True)

# last line of defence: search every byte of an uncompressed copy for folder paths, e-mails and private words.
# Blender keeps fixed-size text buffers, so old paths can survive in the bytes even when no setting shows them.
import re
import tempfile
raw_path = os.path.join(tempfile.mkdtemp(prefix='release_scan_'), 'raw.blend')
bpy.ops.wm.save_as_mainfile(filepath=raw_path, copy=True, compress=False)
raw = open(raw_path, 'rb').read()
os.remove(raw_path)
leaks = set()
for rx in (rb'/home/[A-Za-z0-9._\-]+', rb'/Users/[A-Za-z0-9._\-]+', rb'(?i)[a-z]:\\{1,2}users\\{1,2}[A-Za-z0-9._\-]+',
           rb'[A-Za-z0-9._%+\-]{2,}@[A-Za-z0-9\-]+\.(?:com|net|org|edu|gov|io|co|uk|us|ca|de|me|dev|app|ai)\b'):
    leaks.update(m.group(0).decode('latin-1') for m in re.finditer(rx, raw))
private = [w.strip().lower() for w in open(_terms, encoding='utf-8') if w.strip() and not w.startswith('#')] \
    if os.path.exists(_terms) else []
leaks.update('private word ' + w for w in private if len(w) >= 4 and w.encode() in raw.lower())
if leaks:
    os.remove(OUT)
    raise SystemExit('RELEASE COPY REFUSED, the saved bytes still hold: %s' % sorted(leaks))
print('byte scan clean (%d MB uncompressed)' % (len(raw) // 2**20))
print('saved copy', OUT)
print('=== END ===')
