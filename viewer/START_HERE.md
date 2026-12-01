# Hand mask face fit viewer - start here

Keep the files in this folder together.

## Open it

1. Install Blender 5.3 or newer from https://www.blender.org/download/ (free).
2. Double-click **OPEN_FACE_FIT_VIEWER.bat**. Blender opens on scene **06 - Face fit viewer** with the **Face Fit** sidebar on the right.
3. If the sidebar is hidden, hover over the 3D view, press **N**, and click the **Face Fit** tab.

## Make it yours

1. Take the ten measurements described in `docs/measuring-guide.md` (in the full package) with calipers.
2. Scroll the sidebar to **Your measurements - millimetres** and type each number into the **You** column. A star marks a number that is still a placeholder.
3. Click **Resize head to these numbers** and wait a few seconds. The **Model** column should now match the **You** column.
4. Press **Ctrl+S** to keep it.

## Fit the hands

- **Wrap** bends both hands back around the face. **Toward face** moves them closer.
- **Face / padding gap** is the space left between face and mask on every surface, 0 to 15 mm.
- **Cut smoothing** (0 to 12 mm) bridges hollows and gives the recess a cleaner surface and edge. About 6 is a good start.
- **Wrist trim** cuts both wrists back, square to each wrist. **No wrist** removes the whole wrist; **Full wrist** puts it back.
- **Show cut only** shows the hands alone with the face recess cut in. Orbit behind them to look into it.

The cut is recalculated on every change, so with the cut preview on, type numbers rather than dragging.

## Use a face scan

If you have a 3D scan of the face (for example from a phone scanning app), open **Your face** and click **Use a face scan instead**. Line the scan up so its eyes sit on the two eye points and its nose on the nose point, then click **Use this scan as the head**. The ten measurements are then not needed. **Back to measured head** undoes it.

## Use a different model

Near the top of the sidebar, click **Replace with new model** and choose a 3D file (STL, OBJ, PLY, GLB or FBX). It is sized, centred on the face and pushed up against it for you. Adjust it with **Size**, **Left / right**, **Up / down**, **Toward face** and the three turn sliders; **Tilt 90**, **Roll 90** and **Turn 90** fix a model that came in lying down. **Back to the hands** undoes it. The recess, print check and exports work on your model the same way.

## Print it

The sidebar is in sections that fold away; click a section name to open it. **Print options** has **Join at index fingers** (one part, no added material), **Strap slots (1 inch)**, **Top strap slots**, **Eye openings**, **Nostril gap** and **Hollow shell**. Orange shapes preview them. Leave Hollow shell off for filament printers. Tick **Advanced settings** near the top for the bridge, padding pockets, drain holes, infill, lying-down export and file type.

1. In **Check and export**, pick your printer, then click **Export fit-test shell** first. Print that shell upright as exported (several hours), hold it to the face, and check it sits evenly. For a smaller, faster test, tick **Contact areas only** first: it keeps just the parts the mask rests on, and **Margin** sets how much extra shell surrounds them.
2. Click **Check for printing** (about 20 seconds). Both hands should say "watertight, one piece". It also reports what each eye can see, the estimated weight, and whether each part fits your printer bed. Red markers show where the wall is under 1.2 mm.
3. Click **Export for printing**. A folder opens with `hand_left.stl`, `hand_right.stl` and `report.txt`. Read the report, then load the two hand files into your slicer.

Files go in the `print_export` folder next to the model, one dated folder per export.

## What this is not

- The head matches ten measurements, not a scan of a face. Print the fit-test shell before the full mask.

The full manual, with pictures, is `docs/user-guide.md` in the package and in the repository.

## Licence

The hand model is (c) 2026 Luke Wisher, licensed CC BY-NC 4.0: make a mask for yourself, change it and share it with credit, but do not sell the model, files made from it or masks printed from it. https://creativecommons.org/licenses/by-nc/4.0/ . The viewer code is MIT. Details are in LICENSE and LICENSE-MODEL.md in the package.
