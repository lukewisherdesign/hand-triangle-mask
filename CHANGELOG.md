# Changelog

## 0.8.1 - privacy and safety audit

- **Model:** the release model no longer carries Blender's unused workspaces. One of them held a file browser that still remembered the folder the file was first saved from on the build machine (`/home/...`), plus stale bytes of an older path. Only the Layout workspace is kept, and the release tool now refuses to save if any folder path, e-mail address or private word is left anywhere in the file's bytes.
- **Privacy check:** `tools/privacy_check.py` now also scans the whole Git history, commit e-mails and time zones, release zips and the .blend inside them (auto-run scripts, linked files, drivers that run Python), secrets in common token formats, hidden characters (Trojan Source), unsafe code in the files users run, and the repository's GitHub settings. It runs on every push (`.githooks/pre-push`) and in GitHub Actions.
- **Issue and pull request templates** warn that they are public and must not contain face measurements, scans or photos.
- **SECURITY.md** explains how to check a download against its SHA-256 checksum.
- **README** has a Safety section: not protective equipment, sight, breathing, eyes, skin and edges, children.

## 0.8.0 - first public release

First public release, and side strap choices.

- **Public release:** code under MIT, hand model, images and documents under CC BY-NC 4.0.
- **Release copy:** `tools/make_release_copy.py` now keeps only the viewer scene (the model is about 65 MB instead of 350 MB), resets every print, model, scan and sidebar option to its default, strips notes about where meshes came from, and refuses to save if a name, file path, e-mail, link or credit is left in the file.

- **Cord pin holes:** under **Side strap fixing**, choose **1 inch strap slot** or **Cord pin holes**, a small round hole on each side (1.5 mm by default) to glue thin elastic cord into.
- **Cut depth:** 0 cuts right through, as before. Any other number makes a blind pocket that deep, cut in from the back (the face side), so nothing shows on the front. The depth is measured from the back of the hand as bent by Wrap.
- **Position:** **In from edge (X)** (3 to 60 mm) and **Up / down (Z)** (-60 to 60 mm) are always shown now, with wider ranges; the inset was an advanced setting before.
- Four new headless checks.

## 0.7.0 - 25 November 2026

Profile cards and two printing guides.

- **Export profile cards:** a new button under **Fit test** in **Check and export**. It writes three flat 3 mm cards on one plate, each the outline of the model face along one line: down the centre line (one notch), across the brow (two notches) and across the cheeks (three notches). They print in about an hour with no supports and show where the fit is off before the fit-test shell is printed.
- **New guides:** [first test print](docs/first-test-print.md) and [printing the final mask](docs/final-print.md), step by step, with renders and slicer figures from the generic head.
- Two new headless checks (102 in total).

## 0.6.1 - 25 November 2026

Safety fix for the fit-test shell.

- **Fit-test shell:** now always cut open around both eyes. The model head has hollow eye sockets, and every earlier version of the shell (0.2.0 to 0.6.0) lined the inside of them, leaving hollow balls that bulged back toward the wearer's eyes. Do not use a shell exported by an earlier version.
- One new headless check that nothing of the shell lies inside or lines the eye sockets (100 in total).
- Found while preparing a print: organic (tree) supports in PrusaSlicer roughly halve the shell's print time compared with the default supports.

## 0.6.0 - 16 November 2026

Sight, straps, comfort, printer checks, face scan. Verified on Windows 11 with Blender 5.3.0 on the neutral release model; see `docs/validation.md` runs 22 to 27.

- **Face scan:** load a 3D scan of the wearer's face, line it up, and use it as the head in place of the ten measurements. An open scan is closed automatically. **Back to measured head** undoes it.
- **Eye openings:** an opening in front of each eye with width, height, spacing and up / down controls; widen them into one slit.
- **Sight check:** every print check reports how much of the view within 30 degrees of straight ahead each eye has, and whether straight ahead is clear.
- **Top strap slots:** a second pair of slots near the top edge for an over-the-head strap.
- **Bridge at the join:** optional added material behind the index fingertips, with size and position controls.
- **Padding pockets:** three round pockets (forehead and cheeks) cut deeper than the recess, with size, depth and position controls; their positions are listed in the report.
- **Drain holes:** two holes per hollow shell, out through the side that faces the wearer.
- **Printer bed:** choose a Prusa printer or type a bed size; the check says whether each part fits, fits if turned, or is too big.
- **Weight and balance:** estimated weight at your infill, the centre of mass, and warnings for a lopsided, front-heavy or heavy mask.
- **Export:** parts can be written lying down, and as STL, 3MF or both.
- **Saved fits:** save, load and delete named sets of sliders and options; **Reset all sliders**.
- **Fit summary:** a one-page HTML sheet of measurements, settings and the last check.
- **Units** for a loaded model: Automatic, millimetres, centimetres, inches or metres.
- **Sidebar:** sections now fold away, and an **Advanced settings** switch hides the fine controls until wanted.
- Corrected: the manual said to lay the fit-test shell down to save support. Slicing showed upright is quicker.
- 21 new headless checks (99 in total).

## 0.5.0 - 16 November 2026

Use your own model. Verified on Windows 11 with Blender 5.3.0 on the neutral release model with a generated blank; see `docs/validation.md` runs 19 to 21.

- **Replace with new model:** a button near the top of the sidebar loads an STL, OBJ, PLY, GLB or FBX file in place of the two hands.
- **Automatic set-up:** units are worked out from the model's size (millimetres, centimetres or metres); a model that is still not mask-sized is scaled to 1.3 head widths; its centre of mass is put on the middle of the face; and it is moved toward the face until it first touches, then 10 mm further.
- **Placement controls:** Size, Left / right, Up / down, Toward face, Tilt, Roll, Turn, quarter-turn buttons, Centre and Size to face. The model stays seated on the face as it is moved or turned.
- The recess, cut smoothing, strap slots, nostril gap, hollow shell, print check, export and fit-test shell all work on the loaded model. Wrap, wrist trim, thumb offsets and the finger join are hidden, because they belong to the hand sculpt.
- **Back to the hands** removes the model again.
- `samples/sample_mask_blank.stl`, a plain blank to try it with.
- 14 new headless checks (78 in total).

## 0.4.0 - 16 November 2026

Smaller fit tests. Verified on Windows 11 with Blender 5.3.0 on the neutral release model; see `docs/validation.md` runs 16 to 18.

- **Contact areas only:** a tick box under the fit-test shell that keeps only the parts of the face the mask rests on (where the hands come within the padding gap of the face).
- **Margin:** 0 to 40 mm of extra shell around the contact areas. Smaller prints faster; larger is easier to hold.
- The Print box shows the size of the last fit-test shell and warns if it came out in more than one piece.
- 3 new headless checks (64 in total).

## 0.3.0 - 16 November 2026

Print options. Verified on Windows 11 with Blender 5.3.0 on the neutral release model; see `docs/validation.md`.

- **Join at index fingers:** the fingers are leaned in slightly so the index fingertips overlap and fuse, with no added material, and the mask exports as one part. Thumb tips that touch are pressed together the same way.
- **Strap slots:** a 27 x 4 mm slot through the outer edge of each hand for 1 inch strap, with height and inset controls.
- **Nostril gap:** an adjustable breathing space around the nostrils, and a nostril clearance reading after each check.
- **Hollow shell:** export hollow parts with a chosen wall thickness, or solid as before.
- **Hand collision check:** each check measures any overlap between the two hands; separate parts that overlap are trimmed so they fit together.
- **Show print result:** a view of the parts exactly as checked or exported. Orange shapes preview each option live.
- 16 new headless checks (61 in total).

Not included: 3MF export, other sculptures, macOS and Linux launchers.

## 0.2.0 - 16 November 2026

Print preparation. Verified on Windows 11 with Blender 5.3.0 on the neutral release model; see `docs/validation.md`.

- **Check for printing:** confirms each hand, with the recess and wrist trim applied, is watertight and in one piece; reports volume and approximate solid weight; samples wall thickness and marks spots under 1.2 mm with red markers that can be shown or hidden. The sidebar says when settings have changed since the last check.
- **Export for printing (STL):** writes `hand_left.stl`, `hand_right.stl` and a reference pair as binary STL in millimetres at 1:1, each sitting on Z = 0, plus `report.txt` with the settings, measurements, sizes, wall-thickness figures and any warnings. Loose specks under 0.5 cm3 are left out. Files go in `viewer/print_export/<date_time>/`.
- **Export fit-test shell:** a 3 mm shell whose inside is the model's face surface with no padding gap, covering the front of the face under the hands, for a test print to hold against the real face before printing the mask.
- 12 new headless checks (45 in total).

Not included: collision check between the two hands, 3MF export, other sculptures, macOS and Linux launchers.

## 0.1.0 - 15 November 2026

First packaged version. Verified on Windows 11 with Blender 5.3.0; see `docs/validation.md`.

- Face Fit sidebar with five view modes and a Boolean preview of the face recess.
- Head resize from ten typed measurements, rebuilt from the stored generic head each time, with out-of-range numbers rejected.
- Fifteen guide points showing where each measurement is taken.
- Wrap, toward-face and padding-gap sliders, thumb offsets, live hand dimensions.
- Cut smoothing for the recess surface and edge.
- Wrist trim square to each wrist, with No wrist and Full wrist buttons.
- Release copy ships with the generic head's own measurements as placeholders and no personal data.
- 33 headless checks, a user manual, a measuring guide, and process evidence.

Not included: printable export, wall-thickness and collision checks, other sculptures, macOS and Linux launchers.
