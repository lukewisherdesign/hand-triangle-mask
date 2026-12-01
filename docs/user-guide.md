# Hand mask face fit - user manual

> For the person fitting the mask. Version 0.7.0, last checked 25 November 2026 on Windows 11 with Blender 5.3.0. Everything described here was run on that set-up; anything else is listed under "Not yet supported".

## 1. Before you start

| You need | Details |
| --- | --- |
| Computer | Windows 11. Other systems are untested. |
| Software | Blender 5.3 or newer, free from https://www.blender.org/download/ |
| The package | `hand-triangle-mask-vX.Y.Z.zip` from the repository's Releases page. The model inside is about 65 MB. |
| Tools | Calipers with a depth rod, a short straight edge, a mirror or a helper |
| Mouse | A three-button mouse with a wheel makes Blender much easier |
| Time | About 10 minutes to install, 15 minutes to measure, 10 minutes to fit |

No account, licence key or internet connection is needed once Blender is installed.

## 2. Install and launch

1. Install Blender with its default options. → Blender appears in the Start menu.
2. Right-click the zip, choose **Extract All**, and extract everything. → You get a folder containing `viewer`, `docs` and other folders.
3. Open `viewer` and double-click **OPEN_FACE_FIT_VIEWER.bat**. → A black window flashes, then Blender opens showing a head with two grey hands over the face, and a **Face Fit** sidebar on the right.

The .bat file only finds Blender and starts it with the model and the sidebar script; you can read it in Notepad.

If the sidebar is missing, move the mouse over the 3D view, press **N**, and click the **Face Fit** tab on the right edge.

![Blender showing the head with the two-hand mask and the Face Fit sidebar](../assets/screenshots/viewer-both-opaque-v0.1.0.png)

*Actual capture, v0.1.0: what you should see after step 3.*

Moving around the 3D view:

| To do this | Do this |
| --- | --- |
| Orbit | Hold the middle mouse button and drag |
| Zoom | Roll the wheel |
| Pan | Hold Shift and the middle mouse button, and drag |

## 3. First run: fit the mask to your face

1. Take the ten measurements in the [measuring guide](measuring-guide.md). → You have ten numbers in millimetres.
2. Click **Head + measurement points**, then **Show / hide point names**. → The hands disappear and fifteen labelled, coloured points appear on the head. Check that each point is where you measured.
3. Scroll the sidebar down to **Your measurements - millimetres**. → A table with a **You** column of boxes and a **Model** column. Every name has a star, meaning it is still a placeholder.

   ![Sidebar scrolled to the measurements table, with one number changed and a warning that says Numbers changed: press Resize](../assets/screenshots/sidebar-numbers-changed-v0.1.0.png)

   *Actual capture, v0.1.0: one number has been typed, so its star has gone and the sidebar asks for a resize.*

4. Double-click a box in the **You** column, type your number, press **Enter**. Repeat for all ten. → Each star disappears. A warning appears: "Numbers changed: press Resize."
5. Click **Resize head to these numbers**. → The mouse pointer shows a wait symbol for a few seconds. The head changes shape, the **Model** column now equals the **You** column, and the sidebar says "Head matches these numbers."
6. Click **Transparent hands**. → The hands reappear, see-through, so you can see the face behind them.

   ![The hands shown see-through over the face](../assets/screenshots/transparent-hands-v0.1.0.png)

   *Actual capture, v0.1.0.*

7. In **Fit - millimetres**, change **Wrap** and **Toward face** until the hands sit where you want them. Type a number or drag. → The hands bend around the face and move closer or further.
8. Set **Face / padding gap** to the compressed thickness of your padding. → Nothing visible changes yet; this sets how much room the recess leaves.
9. Set **Cut smoothing** to 6. → Nothing visible changes yet.
10. Click **Show cut only**. → After a few seconds the head disappears and the hands show a hollow where the face sits. Orbit round to the wearer's side to look into it.

    ![Backs of the hands with the face recess cut in](../assets/screenshots/cut-smoothing-6mm-v0.1.0.png)

    *Actual capture, v0.1.0: the recess with cut smoothing at 6.*

11. Press **Ctrl+S**. → The title bar loses its star. Your numbers and settings are saved in `viewer/hand_mask_face_fit.blend`.

## 4. Task guides

### Change a measurement later

1. Open the viewer and open the **Your face** section.
2. Type the new number in the **You** column. → "Numbers changed: press Resize."
3. Click **Resize head to these numbers**. → **Model** matches **You** again.
4. Press **Ctrl+S**.

Every resize starts again from the original generic head stored in the file, so repeated changes do not pile up. **Put the numbers back** appears while the boxes differ from the head, and returns them to the numbers the head was last built from.

### Remove the wrists

1. In **Wrist - millimetres**, click **No wrist**. → **Wrist trim** jumps to 41 and both wrists are cut off flat where the hands begin. The cut is square to each wrist, not level with the floor.
2. To cut less, type a smaller number in **Wrist trim**. To cut further into the heel of the hand, type up to 51.
3. Click **Full wrist** to put the wrists back. → **Wrist trim** returns to 0.

![The two hands alone, seen from in front and below, with both wrists cut off flat](../assets/screenshots/no-wrist-from-below-v0.1.0.png)

*Actual capture, v0.1.0: No wrist.*

### Look at the recess

1. Click **Show cut only**. → Hands alone, with the recess cut in.
2. Orbit to the wearer's side.
3. Click **Boolean cut preview** to switch the cut off before adjusting sliders again. → The sliders respond quickly again.

**Boolean cut preview** also works in the other views, so you can see the recess with the face in place.

### Move a thumb

1. Tick **Advanced settings** near the top of the sidebar, then open **Thumb offsets** at the bottom.
2. Type an offset in metres for **Left** or **Right** (0.01 is 10 mm). Negative Y moves the thumb tip away from the face; negative Z moves it down.
3. To reset, type 0 in all three boxes.

### Use your own model instead of the hands

![The sample blank sitting on the face, with the Mask model box in the sidebar](../assets/screenshots/own-model-v0.5.0.png)

*Actual capture, v0.5.0: the sample blank after **Replace with new model**. The red banner is Blender's own.*

1. Near the top of the sidebar, click **Replace with new model**. → A file window opens.
2. Choose your model file (STL, OBJ, PLY, GLB or FBX) and click **Replace with new model**. → The hands disappear and your model appears on the face. To try it first, use `samples/sample_mask_blank.stl`.
3. Read the line under the file name, for example "Read as millimetres", and check the size under **Model dimensions**. If the size is wrong, type the length of the model's longest side into **Size**.
4. If the model came in lying down or facing the wrong way, click **Tilt 90**, **Roll 90** or **Turn 90** until it is upright and facing forward.
5. Adjust **Left / right**, **Up / down** and the **Tilt**, **Roll** and **Turn** sliders until it sits where you want it.
6. Set **Toward face**. 0 means the model just touches the face; larger numbers push it in, which makes the recess deeper.
7. Click **Boolean cut preview** and **Show cut only** to see the recess. → From here on, everything works as it does for the hands: padding gap, cut smoothing, print options, **Check for printing**, the exports and the fit-test shell.
8. Press **Ctrl+S** to keep it. Click **Back to the hands** to remove your model again.

![The blank from behind with a hollow the shape of a nose and lips](../assets/screenshots/own-model-recess-v0.5.0.png)

*Actual capture, v0.5.0: **Show cut only** from the wearer's side.*

What the viewer does for you when the file loads:

- **Units.** A model file does not always say what its numbers mean. The viewer assumes a mask is between 80 and 450 mm on its longest side and reads the file as millimetres, centimetres or metres, whichever makes sense. If none does, it makes the model 1.3 head widths wide and you set the size yourself.
- **Centre.** The model's centre of mass is placed on the middle of the face: on the centre line, halfway between the brow line and the chin.
- **Seat.** The model is moved toward the face until it first touches, then 10 mm further. It is seated again every time you move, turn or resize it, so it never floats in front of the face or disappears inside the head.

Things to know:

- **Centre** puts the model back on the middle of the face. **Size to face** makes it 1.3 head widths wide.
- Wrap, the wrist trim, the thumb offsets and **Join at index fingers** are hidden while your model is loaded. They belong to the hand sculpt.
- Strap slots are cut through the left and right edges of your model at the slot height.
- The model should be one closed solid. If the sidebar says "Not a closed solid", the preview still works but the print check will report holes; repair the model in the program that made it.
- Loading a model does not copy the file. If you save, the model is stored inside the .blend.

### Find your way round the sidebar

![The sidebar in folding sections with Advanced settings ticked](../assets/screenshots/sidebar-sections-v0.6.0.png)

*Actual capture, v0.6.0.*

The sidebar is in sections: **Mask model**, **Fit**, **Wrist**, **Your face**, **Print options**, **Check and export**, **Saved fits** and **Dimensions**. Click a section's name to fold it away or open it. **Advanced settings**, under the view buttons, shows the fine controls: join overlap, the bridge, slot positions, padding pockets, shell wall, drain holes, infill, lying-down export, file type and the thumb offsets. Leave it off until you need them.

### Use a face scan instead of measurements

![A green scan of a face being lined up over the model head, with the scan controls in the sidebar](../assets/screenshots/face-scan-lining-up-v0.6.0.png)

*Actual capture, v0.6.0: a stand-in scan (made from the generic head, not a person) being lined up.*

A 3D scan follows the real face everywhere, where ten measurements only pin it at ten places. Phone scanning apps can export one as OBJ, PLY, STL or GLB.

1. Open **Your face** and click **Use a face scan instead**. Choose the scan file. → The scan appears in green over the model head, with its nose tip on the model's nose tip, and the view switches to the head and guide points.
2. Check the size. If it is clearly wrong, set **Units**; use **Size %** only for small corrections.
3. If the scan is lying down or facing away, click **Tilt 90**, **Roll 90** or **Turn 90**.
4. Use **Tilt**, **Roll**, **Turn**, **Left / right**, **Up / down** and **Forward / back** until the scan's eyes sit on the two eye points and it faces straight ahead. The guide points stay where they are; you are moving the scan to them.
5. Click **Use this scan as the head**. → After a few seconds the scan becomes the head. The recess, the sight check, the padding pockets and the fit-test shell now all follow the scanned surface.
6. Press **Ctrl+S**. **Back to measured head** removes the scan and rebuilds the head from your measurements.

![The scanned face as the head, with the hands in place](../assets/screenshots/face-scan-as-head-v0.6.0.png)

*Actual capture, v0.6.0.*

- A scan of the face alone, with no back, is closed for you by running its edge straight back.
- The measurement table is hidden while a scan is the head, because the numbers are not used.
- Lining up is by eye. Eye, strap and pocket heights are measured from the guide points, so put the scan's eyes on the eye points.
- A face scan is personal. It is stored inside your .blend when you save. Do not share that file unless you mean to share the face.

### Print a fit test first

The [first test print guide](first-test-print.md) takes you through it step by step, and [printing the final mask](final-print.md) carries on from there.

![The Check and export section with the Fit test heading, the Export profile cards button and the Contact areas only tick box](../assets/screenshots/sidebar-fit-test-v0.7.0.png)

*Actual capture, v0.7.0.*

**Profile cards first.** In **Check and export**, under **Fit test**, click **Export profile cards**. → A folder opens with `profile_cards.stl` and `report.txt`: three flat 3 mm cards, each the outline of the face along one line, with one, two or three notches to tell them apart. They print flat in about an hour with no supports. Hold each to the face; the guide has a table of what each kind of gap means.

1. In **Check and export**, click **Export fit-test shell**. → After about 20 seconds a folder opens with `fit_test_shell.stl` and `report.txt`.
2. Print the shell. It is 3 mm thick and covers the front of the face from the forehead to the tip of the nose (about 145 x 150 mm on the generic head). Its inside is the model's face with no padding gap, so it should touch your face. Expect a print of several hours. It is cut open around both eyes; close your eyes while you bring it to your face. **Do not use a shell exported by version 0.6.0 or earlier**: those lined the model's hollow eye sockets and bulged back toward the eyes. In PrusaSlicer, choose **organic** supports; they took about half the time of the default supports. Print it upright as exported: sliced with default supports, the contact-only shell took 8 h 5 min upright against 9 h 50 min and 12 h 30 min lying on its front or back.
3. Hold it to the face. It should sit evenly without rocking or gaps. If it does not, re-check the measurements before printing the mask.

#### A smaller, faster fit test

![The Print box with Contact areas only ticked and the Margin slider below it](../assets/screenshots/fit-test-options-v0.4.0.png)

1. In **Check and export**, under **Fit test**, tick **Contact areas only**. → A **Margin** slider appears.
2. Set **Margin**: how many millimetres of extra shell to keep around the places the mask rests on the face. 0 keeps only the contact areas.
3. Click **Export fit-test shell**. → The section shows the size of the result, for example "test: 51 cm3, 1 piece".

On the generic head at the starting fit with Cut smoothing 6, sliced upright with supports:

| Setting | Shell | Filament | Print time |
| --- | --- | --- | --- |
| Whole shell (box not ticked) | 83 cm3 | 109 cm3 | 8 h 32 min |
| Contact only, margin 20 | 73 cm3 | 77 cm3 | 6 h 57 min |
| Contact only, margin 8 | 51 cm3 | 56 cm3 | 5 h 57 min |
| Contact only, margin 0 | 32 cm3 | 38 cm3 | 4 h 18 min |

- The contact areas follow the current fit. Change Wrap, Toward face or the Padding gap and the test shell changes with them.
- With a small margin the shell has an open triangle in the middle and narrow bridges, so it flexes more than the whole shell. If it says more than one piece, raise the margin.
- A margin of 40 mm usually gives the whole shell back.

### Choose print options

The **Print options** section has these four and several more, described under "More print options" below. Each shows an orange preview shape in the 3D view as soon as you switch it on; the real change is made when you check or export.

1. **Join at index fingers.** Tick it to export the mask as one part. → A small orange marker appears where the index fingertips meet. The fingers are leaned in very slightly (about 2 mm at the tips, fading to nothing lower down) so the fingertips overlap and fuse. No material is added and the triangle keeps its shape. **Join overlap** sets how far each fingertip pushes into the other; more is stronger. If the thumb tips touch, they are pressed together in the same way.
2. **Side strap fixing.** Choose **1 inch strap slot** (a 27 x 4 mm slot for 1 inch elastic or hook-and-loop strap) or **Cord pin holes** (a small round hole for thin elastic cord; **Hole size**, 1.5 mm by default, about 0.3 mm more than the cord), then tick **Cut it**. → An orange shape shows each cut. **Cut depth** 0 goes right through; any other number makes a blind pocket that deep, cut in from the back (the face side) so nothing shows on the front, for gluing a cord or strap end in. **In from edge (X)** moves both cuts in from the outer edge; **Up / down (Z)** moves them up or down from the eye line.
3. **Nostril gap.** Drag it above 0 to clear a breathing space of that radius around the base of the nostrils. → An orange blob shows the space. After a check, **Check and export** tells you how far the nearest part is from the nostrils, so you can see whether a gap is needed at all.
4. **Hollow shell.** Tick it to export hollow parts with the wall thickness set by **Shell wall**, instead of solid parts. Leave it off for filament printers: see the note below.

![Head with see-through hands, an orange marker at the index fingertips, two orange bars through the outer edges of the hands and an orange blob under the nose; the Print box shows the options ticked](../assets/screenshots/print-options-v0.3.0.png)

*Actual capture, v0.3.0: join, strap slots and a 12 mm nostril gap switched on. The grey tooltip and the red banner are Blender's own and not part of the viewer.*

**Solid or hollow?** On a filament printer, export solid and set a low infill in the slicer. Sliced with supports, the hollow left hand used more filament and time (115 cm3, 12 hours) than the solid one at 15 percent infill (85 cm3, 7 hours), because the slicer fills the hollow with support. The hollow shell is meant for resin printing, where you add drain holes in the slicer; the hollow spaces are sealed as exported.

**One part or two?** The joined mask is about 264 mm wide on the generic head and is held together only where the fingertips overlap, so handle it gently. It did not fit a 200 mm print bed. If your printer is smaller, leave the join off and print the hands separately.

### More print options

![See-through hands with orange previews of an eye slit, strap slots and padding pockets](../assets/screenshots/eye-and-strap-options-v0.6.0.png)

*Actual capture, v0.6.0: eye openings widened into a slit, side and top strap slots, and padding pockets.*

- **Eye openings.** Cuts an opening in front of each eye. **Opening width** and **Opening height** set its size; at a width near **Eye spacing** the two join into one slit. **Up / down** moves them from the eye line. Set **Eye spacing** to the distance between your pupils; the sight check uses it too.
- **Top strap slots.** A second pair of 27 x 4 mm slots near the top edge, for a strap over the head that stops the mask sliding down. On the hand sculpt each slot cuts across two fingers, so check the print result before relying on it. With Advanced settings: **From centre** and **Below top edge**.
- **Bridge at the join** (Advanced, with Join ticked). Adds a small bridge of material behind the index fingertips. **Bridge size**, **Bridge up / down** and **Bridge toward face** place it. Unlike the join itself, this adds material; it sits behind the fingers.
- **Padding pockets** (Advanced). Three round pockets, at the forehead and each cheek, cut deeper than the recess by **Pad depth** so foam pads have a seat. **Pad width**, **Forehead height**, **Cheeks apart** and **Cheeks down** place them. A pocket only appears where the mask covers that spot. The export report lists their centres for use in other software.
- **Drain holes** (Advanced, with Hollow shell ticked). Drills one hole at the lowest point of each hollow and one at the highest, out through the side that faces the wearer, so resin can drain.

### Check sight, weight and the printer bed

![The print result with strap slots cut, and the start of the Check and export results](../assets/screenshots/sight-check-v0.6.0.png)

*Actual capture, v0.6.0: the print result and the first check results. The sight, weight and balance lines follow further down the same section.*

Choose your printer at the top of **Check and export**: a Prusa model, or **Other** to type a bed size. Then every **Check for printing** also reports:

- **Sight.** For each eye, the share of everything within 30 degrees of straight ahead that it can see past the mask, and whether straight ahead is clear. On the generic head at the starting fit the eyes look through the triangle between the hands and see about 80 percent.
- **Weight.** An estimate in PLA at your infill (set **Infill %** under Advanced settings).
- **Balance.** A warning if the mask is lopsided by more than 10 mm, front-heavy with no top strap, or over 400 g. These are rules of thumb, not measurements.
- **Bed.** For each part: fits, fits if turned, or too big. The joined hand mask is about 264 mm wide and is too big for a 250 mm bed. Print the hands separately, or cut the part in your slicer; PrusaSlicer's Cut tool (key C) can add pegs.

Under Advanced settings, **Lay parts** exports the parts lying down and **File type** writes STL, 3MF or both. Upright is the starting choice for a reason: sliced with supports, the left hand took 7 h 29 min upright against 10 h 22 min lying face side down. Your printer and settings may differ, so the choice is yours.

### Save a fit and print a summary

1. Open **Saved fits**, type a name and click **Save**. → Every slider and print option is stored under that name. Press **Ctrl+S** to keep it in the file.
2. To go back to it later, pick it in the list and click **Load**. **Delete** removes it.
3. **Reset all sliders** puts every slider and option back to how it started. It does not touch your measurements.
4. In **Check and export**, click **Export fit summary**. → A folder opens with `fit_summary.html`. Open it in a browser and print it: one page with the measurements, sliders, options and the last check.

### Check and export the mask

1. Click **Check for printing**. → After 20 to 40 seconds the box shows each part as "watertight, one piece", its volume and approximate weight, the area where the wall is under 1.2 mm, "Hands do not collide", and how far the nearest part is from the nostrils. Red markers appear on the thin spots.
2. **Show / hide thin areas (red)** turns the markers on and off. Thin spots are normal along the edge of the recess, where it meets the outside of the hand.
3. If the box says "Settings changed: check again", a slider or measurement has changed since the check. Click **Check for printing** again.
4. Click **Export for printing**. → After about 30 seconds a folder opens with `hand_left.stl`, `hand_right.stl`, `both_hands_reference.stl` and `report.txt`.
5. Read `report.txt`. Under **Warnings** it should say "none". Load `hand_left.stl` and `hand_right.stl` into your slicer; they are in millimetres at full size and already sit flat on Z = 0. The reference file shows both hands in position and is not for printing.

![Backs of the hands with small red markers along the edge of the recess, and the Print box showing both hands watertight and in one piece with their volumes](../assets/screenshots/print-check-v0.2.0.png)

*Actual capture, v0.2.0: after **Check for printing**, with Cut smoothing 6 and No wrist. The red banner at the bottom is Blender reporting that it could not reach its online asset library; it is not part of the viewer.*

After a check, click **Show print result** in the list of views at the top of the sidebar to see the parts exactly as they will be exported, with the join, slots and gap applied. Click any other view to go back.

![The joined mask shown alone with a strap slot near each outer edge and red thin-wall markers; the Print box reports one watertight piece, no collision and the nostril clearance](../assets/screenshots/print-result-v0.3.0.png)

*Actual capture, v0.3.0: **Show print result** after a check with join and strap slots on.*

With the join on, the export is a single `mask_joined.stl`. With the hollow shell on, the file names end in `_shelled`.

Each export goes in its own dated folder inside `viewer/print_export/`, so earlier exports are kept.

### Read the size of the mask

**Dimensions - millimetres** (closed until you click its name) shows width, height and depth of each hand and of the pair as currently displayed, including any cut and trim. "Left" is the wearer's left, which is on the right of the screen when you face the mask. **Show / hide dimension boxes** draws a box round each hand.

## 5. Settings and options

| Control | Default | Range | What it does |
| --- | --- | --- | --- |
| Head + measurement points | off | | Head and guide points only |
| Both opaque | on | | Head and hands, solid |
| Transparent face | off | | See the hands through the face |
| Transparent hands | off | | See the face through the hands |
| Show cut only | off | | Hands alone with the recess; switches the cut preview on |
| Boolean cut preview | OFF | | Shows or hides the recess in any view. Nothing is permanently cut |
| Show / hide measurement points | shown | | The fifteen guide points |
| Show / hide point names | hidden | | A label beside each guide point and thumb handle |
| Wrap | 15 | 0 to 45 mm | Bends both hands back around the face |
| Toward face | 16 | -10 to 25 mm | Moves both hands toward the face, 1 mm per mm |
| Face / padding gap | 5 | 0 to 15 mm | Enlarges the recess by this much on every surface. Does not move the hands |
| Cut smoothing | 0 | 0 to 12 mm | Bridges hollows and creases up to about twice this wide, evens out the recess and cleans its edge. Only fills hollows; it does not make the recess tighter on the face |
| Wrist trim | 0 | 0 to 51 mm | Cuts both wrists back, square to each wrist. 41 removes the whole wrist |
| No wrist / Full wrist | | | Set Wrist trim to 41 or 0 |
| You (ten boxes) | generic head | see the measuring guide | The wearer's measurements |
| Resize head to these numbers | | | Rebuilds the head, guide points and recess shape from the ten numbers |
| Put the numbers back | | | Returns the boxes to the numbers the head was last built from |
| Thumb offsets | 0, 0, 0 | metres | Moves each thumb tip |
| Show print result | off | | Shows the parts as last checked or exported. Needs a check first |
| Replace with new model | | | Loads an STL, OBJ, PLY, GLB or FBX file in place of the hands |
| Size | from the file | 20 to 1000 mm | Length of the loaded model's longest side |
| Left / right | 0 | -100 to 100 mm | Sideways from the centre line; positive is the wearer's left |
| Up / down | 0 | -150 to 150 mm | Up or down from the middle of the face |
| Toward face (your model) | 10 | -30 to 80 mm | How far the model is pushed in past first contact |
| Tilt, Roll, Turn | 0 | -180 to 180 degrees | Turns the model about its centre of mass |
| Tilt 90, Roll 90, Turn 90 | | | A quarter turn each |
| Centre / Size to face | | | Back to the middle of the face / 1.3 head widths wide |
| Back to the hands | | | Removes your model and shows the hands |
| Advanced settings | off | | Shows the fine controls |
| Use a face scan instead | | | Loads a 3D scan of the face to use as the head |
| Units (scan or model) | Automatic | mm, cm, inches, m | What the numbers in the file mean |
| Eye openings | off | | An opening in front of each eye |
| Opening width / height | 30 / 12 | 6 to 90 / 3 to 50 mm | Size of each eye opening |
| Eye spacing | 64 | 40 to 90 mm | Distance between the pupils |
| Top strap slots | off | | A slot near the top edge on each side |
| Bridge at the join | off | size 4 to 30 mm | Added material behind the fingertips |
| Padding pockets | off | 10 to 50 mm wide, 1 to 10 mm deep | Seats for foam pads |
| Drain holes | off | 2 to 10 mm | Holes into each hollow |
| Printer | Prusa MK4 / MK3S+ | | Bed size used by the print check |
| Infill % | 15 | 0 to 100 | Used only for the weight estimate |
| Lay parts | As posed (upright) | | Which way up the exported files lie |
| File type | STL | STL, 3MF, both | Export file type |
| Saved fits | | | Save, load, delete; Reset all sliders |
| Export fit summary | | | Writes a one-page sheet |
| Join at index fingers | off | | Leans the fingers in so the index fingertips fuse; exports one part |
| Join overlap | 1.5 | 0.5 to 4 mm | How far each fingertip pushes into the other |
| Strap slots (1 inch) | off | | A 27 x 4 mm slot through the outer edge of each hand |
| Slot height | 0 | -30 to 40 mm | Height of the slots above the eye line |
| Slot inset | 12 | 8 to 30 mm | Distance of the slots in from the outer edge |
| Nostril gap | 0 | 0 to 25 mm | Radius of the breathing space cleared around the nostrils |
| Hollow shell | off | | Exports hollow parts instead of solid |
| Shell wall | 2.4 | 1.6 to 6 mm | Wall thickness of the hollow shell |
| Check for printing | | | Builds the parts with every option applied; checks they are watertight and in one piece, whether the hands collide and how clear the nostrils are; marks walls under 1.2 mm in red |
| Show / hide thin areas (red) | shown after a check | | The red thin-wall markers |
| Export for printing (STL) | | | Writes each hand as STL in millimetres, plus a report |
| Export profile cards | | | Writes three flat 3 mm cards, each the outline of the face along one line, for a one-hour fit check |
| Contact areas only | off | | Fit-test shell: keeps only the parts of the face the mask rests on |
| Margin | 8 | 0 to 40 mm | Fit-test shell: extra shell kept around the contact areas |
| Export fit-test shell | | | Writes a 3 mm shell of the model's face surface, with no padding gap, for a trial print |

## 6. Files and data

| What | Where | Notes |
| --- | --- | --- |
| The model, your measurements and all settings | `viewer/hand_mask_face_fit.blend` | Saved with Ctrl+S. About 350 MB |
| Blender's automatic backup | `viewer/hand_mask_face_fit.blend1` | The previous save. Safe to delete |
| The sidebar | `viewer/fit_viewer_panel.py` | Must stay next to the .blend |
| The launcher | `viewer/OPEN_FACE_FIT_VIEWER.bat` | Must stay next to the .blend |
| Print exports | `viewer/print_export/<date_time>/` | STL files and `report.txt`, one folder per export. Safe to delete |

To back up your fit, copy the whole `viewer` folder. To start again from scratch, extract the zip again into a new folder. Nothing is written anywhere else on the computer, and there are no log files.

## 7. Troubleshooting

| What you see | Likely cause | What to do |
| --- | --- | --- |
| "Blender 5.3 or newer was not found" | Blender is not installed in the usual place | Install Blender with its default options. An untested alternative: open `hand_mask_face_fit.blend` in Blender yourself, go to the **Scripting** tab, choose the text `fit_viewer_panel.py` and click **Run Script** |
| "hand_mask_face_fit.blend is missing" | The files were taken from the Git repository, or only partly extracted | Use the release zip and extract all of it |
| No **Face Fit** tab | The sidebar is hidden, or the script did not run | Press **N** over the 3D view. If there is still no tab, start again with the .bat file rather than opening the .blend directly |
| "This panel works in scene 06" | Blender is showing one of the older scenes | Click **Go to scene 06** in the sidebar |
| A red message naming a measurement when you click Resize | That number is outside what the model can reach | Check the number. Nothing was changed. **Put the numbers back** restores the boxes |
| "... do not fit together" | Two numbers contradict each other, for example Brow to tip larger than Face height allows | Re-measure both |
| The head looks far too big or misshapen | A measurement was taken at a different place from the guide point | Compare each guide point with where you measured. An early version of this project produced a 277 mm deep head for exactly this reason |
| Sliders are very slow | The cut preview or wrist trim is on, so the cut is recalculated on every change (about 2 to 8 seconds) | Type numbers instead of dragging, or switch **Boolean cut preview** off while adjusting |
| The recess edge looks ragged | Cut smoothing is 0 | Set **Cut smoothing** to about 6. |
| "Save the file first" when exporting | The .blend has never been saved, so there is no folder to export into | Press **Ctrl+S**, then export again |
| Check says "HAS HOLES" or "2 pieces" | The recess has cut through a hand, or a slider setting creates a tiny gap | Reduce **Toward face** or **Face / padding gap** slightly, then check again. Do not print until both hands say "watertight, one piece" |

## 8. Limits and known issues

- The head is a generic head stretched to ten measurements, not a scan. Treat the recess as a starting point and test it with a small print.
- The four depth and height measurements (5, 8, 9 and 10) are hard to take accurately on yourself. Small errors there change the recess most.
- Where "No wrist" cuts (41 mm) was judged by eye on this sculpture.
- Only Windows 11 with Blender 5.3.0 has been tested.

Not yet supported:

| Feature | Status |
| --- | --- |
| 3MF export (STL works) | Planned |
| Using a different sculpture | Planned |
| macOS and Linux launchers | Planned |
| Fitting from a 3D scan of the face | Planned |

## 9. Uninstall

1. Delete the extracted folder.
2. Uninstall Blender from Windows **Settings > Apps** if you no longer need it.

## 10. Getting help

Open an issue on the repository's GitHub page. Include the viewer version (shown in the sidebar, for example 0.8.0), your Blender version (**Help > About Blender**), your Windows version, what you clicked, and the exact wording of any message. Do not post face measurements or photos of a person in an issue: issues are public.
