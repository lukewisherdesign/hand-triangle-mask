# Rebuilding and maintaining the viewer

For developers. End users do not need any of this.

## What you can and cannot rebuild

Scene 06 can be rebuilt from the earlier Blender file that holds scenes 01 to 05 (the split, wrapped and rigged hands). That earlier file is **not distributed**. The released `viewer/hand_mask_face_fit.blend` holds only scene 06: `tools/make_release_copy.py` removes the working history.

The rebuild was verified on 15 November 2026 (see [validation](validation.md), run 5).

## The four build steps

Run from the repository root. `SRC` is the earlier file, `OUT` is the new file. Each step exits with code 1 if something fails.

```
blender -b SRC --python-exit-code 1 --python build_scripts/build_scene06.py -- OUT viewer/fit_viewer_panel.py viewer/START_HERE.md
blender -b OUT --python-exit-code 1 --python build_scripts/calibrate_head.py -- viewer/fit_viewer_panel.py viewer/START_HERE.md
blender -b OUT --python-exit-code 1 --python build_scripts/upgrade_measurements.py -- viewer/fit_viewer_panel.py viewer/START_HERE.md
blender -b OUT --python-exit-code 1 --python build_scripts/add_trim_and_smoothing.py -- viewer/fit_viewer_panel.py viewer/START_HERE.md
```

| Step | Script | What it does | Run again? |
| --- | --- | --- | --- |
| 1 | `build_scene06.py` | Creates scene 06: head and neck trimmed at the neck, recess cutter, fit control, independent copies of the hands, eleven guide points, Boolean preview. Saves a new file; `SRC` is not touched | No. Refuses if scene 06 exists |
| 2 | `calibrate_head.py` | Historical first resize. With the neutral starting values it leaves the head unchanged. It is still needed because it stores the generic mesh copy that later steps use | No. Refuses if already run |
| 3 | `upgrade_measurements.py` | Re-places the guide points, adds the points for measurements 6 to 10, adds `VIEW_MEASUREMENTS`, and calls the sidebar's `resize_head` | Yes. Keeps numbers already in the file. `--nosave` for a dry run |
| 4 | `add_trim_and_smoothing.py` | Adds the wrist trim and the cut smoothing | Yes. `--nosave` for a dry run |

Steps 3 and 4 edit a file in place and keep the user's slider settings. Step 1 starts from scratch, so anything saved in an existing viewer file is lost.

## Tests

```
tests\RUN_TESTS.bat
```

or

```
blender -b viewer/hand_mask_face_fit.blend --python-exit-code 1 --python tests/test_all.py -- viewer/fit_viewer_panel.py
```

102 checks, about 24 minutes on the validation machine, nothing saved. Output goes to `tests/last_run.log` when the .bat is used.

## Making a release copy

```
blender -b WORKING.blend --python tools/make_release_copy.py -- viewer/hand_mask_face_fit.blend viewer/fit_viewer_panel.py viewer/START_HERE.md
```

Resets the ten measurements to the generic head's own values, resets the sliders and thumbs, removes notes that hold a previous wearer's measurements, refreshes the two text blocks stored in the file, and saves a copy. The working file is never saved.

## Capturing screenshots

```
blender viewer/hand_mask_face_fit.blend --python viewer/fit_viewer_panel.py --python tools/capture_screenshots.py -- assets/screenshots v0.1.0
```

Opens a Blender window for about a minute and a half, captures nine screenshots, and quits without saving. Do not touch the window while it runs. Record each run in [visual-assets.md](visual-assets.md).

## Things that will bite you

- Never save the .blend while the user has it open in Blender; one of the two saves will be lost.
- A new scene has no dependency graph in background mode. Evaluate temporary objects in the context scene.
- A hidden object (the recess cutter) is only evaluated while something visible depends on it. Turn the cut preview on before measuring it.
- Drivers must stay "simple expressions" (arithmetic, comparisons, `min`, `max`), otherwise they need Blender's auto-run-scripts setting.
- Windows `Compress-Archive` fails on the large .blend. Use `tar.exe -a -c -f name.zip folder`.
- Blender writes a `.blend1` backup next to every saved file. Keep it out of zips.
